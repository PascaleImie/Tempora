from rest_framework import serializers
from .models import Contract, WorkDay, WeeklySummary, ReportInitial
from decimal import Decimal


class ContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = '__all__'


class WorkDaySerializer(serializers.ModelSerializer):
    temps_travaille = serializers.SerializerMethodField()
    ecart = serializers.SerializerMethodField()
    type_jour_display = serializers.CharField(source='get_type_jour_display', read_only=True)
    pause_midi = serializers.SerializerMethodField()
    pause_ajustee = serializers.SerializerMethodField()

    class Meta:
        model = WorkDay
        fields = [
            'id', 'date', 'heure_debut_matin', 'heure_fin_matin',
            'heure_debut_aprem', 'heure_fin_soir', 'type_jour',
            'type_jour_display', 'est_teletravail', 'temps_travaille', 'ecart',
            'pause_midi', 'pause_ajustee',
        ]

    def get_temps_travaille(self, obj):
        return float(obj.temps_travaille_heures())

    def get_ecart(self, obj):
        return float(obj.ecart_heures())

    def get_pause_midi(self, obj):
        return obj.pause_midi_minutes()

    def get_pause_ajustee(self, obj):
        return obj.pause_ajustee()

    def validate_date(self, value):
        if value.weekday() == 6:
            raise serializers.ValidationError("Impossible de saisir une journée un dimanche.")
        return value

    def validate(self, data):
        from datetime import timedelta
        from .services import get_quota_recup_hv, get_compteur_mensuel, is_bimestre_exclu

        type_jour = data.get('type_jour') or (self.instance.type_jour if self.instance else None)
        day_date  = data.get('date')      or (self.instance.date      if self.instance else None)

        if type_jour not in [WorkDay.TYPE_RECUP, WorkDay.TYPE_DEMI_RECUP] or day_date is None:
            return data

        exclude_id = self.instance.id if self.instance else None
        cost_dj = Decimal('2') if type_jour == WorkDay.TYPE_RECUP else Decimal('1')

        # Règle bimestre juillet/août
        if is_bimestre_exclu(day_date.month):
            raise serializers.ValidationError(
                "Récupération HV impossible en juillet/août (bimestre exclu)."
            )

        # Règle mensuelle : 1 seule entrée récupération par mois calendaire
        entries_mois = WorkDay.objects.filter(
            date__year=day_date.year,
            date__month=day_date.month,
            type_jour__in=[WorkDay.TYPE_RECUP, WorkDay.TYPE_DEMI_RECUP],
        )
        if exclude_id:
            entries_mois = entries_mois.exclude(id=exclude_id)
        if entries_mois.exists():
            raise serializers.ValidationError(
                "Une seule récupération HV est autorisée par mois calendaire "
                f"({entries_mois.first().date} est déjà posée ce mois-ci)."
            )

        # Vérification des quotas
        quota = get_quota_recup_hv(day_date.year, day_date, exclude_id=exclude_id)
        if cost_dj > Decimal(str(quota['reste_annee_dj'])):
            raise serializers.ValidationError(
                f"Quota annuel de récupération HV atteint "
                f"({quota['utilise_annee_j']}j utilisés / {quota['plafond_annuel_j']}j max)."
            )
        if cost_dj > Decimal(str(quota['reste_trimestre_dj'])):
            raise serializers.ValidationError(
                f"Quota trimestriel de récupération HV atteint "
                f"({quota['utilise_trimestre_j']}j utilisés / {quota['plafond_trimestriel_j']}j max ce trimestre)."
            )
        if cost_dj > Decimal(str(quota['reste_bimestre_dj'])):
            raise serializers.ValidationError(
                f"Quota bimestriel de récupération HV atteint "
                f"({quota['utilise_bimestre_j']}j utilisés / {quota['plafond_bimestriel_dj'] / 2:.1f}j max ce bimestre)."
            )

        # Vérification du solde compteur
        contract = Contract.objects.first()
        if contract:
            cost_h = contract.heures_contractuelles_par_jour * (cost_dj / 2)
            veille = day_date - timedelta(days=1)
            compteur = get_compteur_mensuel(day_date.year, day_date.month, veille)
            solde = Decimal(str(compteur['compteur_actuel']))
            if solde < cost_h:
                raise serializers.ValidationError(
                    f"Crédit insuffisant pour cette récupération. "
                    f"Compteur : {float(solde):.2f}h, coût : {float(cost_h):.2f}h."
                )

        return data


class ReportInitialSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportInitial
        fields = '__all__'

    def validate(self, data):
        annee = data.get('annee')
        mois  = data.get('mois')
        solde = data.get('solde', Decimal('0'))
        if not (1 <= mois <= 12):
            raise serializers.ValidationError({'mois': "Le mois doit être entre 1 et 12."})
        if solde > Decimal('8'):
            raise serializers.ValidationError(
                {'solde': f"Le report initial ne peut pas dépasser le plafond de 8h (valeur : {solde}h)."}
            )
        return data


class WeeklySummarySerializer(serializers.ModelSerializer):
    jours = serializers.SerializerMethodField()

    class Meta:
        model = WeeklySummary
        fields = '__all__'

    def get_jours(self, obj):
        from datetime import timedelta
        jours = []
        for i in range(5):
            date = obj.semaine + timedelta(days=i)
            try:
                wd = WorkDay.objects.get(date=date)
                jours.append(WorkDaySerializer(wd).data)
            except WorkDay.DoesNotExist:
                jours.append({'date': str(date), 'type_jour': None})
        return jours
