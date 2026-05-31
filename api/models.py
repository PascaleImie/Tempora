from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal


class Contract(models.Model):
    heures_contractuelles_par_jour = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal('7.60')
    )
    solde_conges_payes = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))
    solde_rtt = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))

    class Meta:
        verbose_name = 'Contrat'

    def __str__(self):
        return f'Contrat ({self.heures_contractuelles_par_jour}h/j, CP={self.solde_conges_payes}, RTT={self.solde_rtt})'


class WorkDay(models.Model):
    TYPE_TRAVAILLE = 'TRAVAILLE'
    TYPE_CP = 'CP'
    TYPE_DEMI_CP_MATIN = 'DEMI_CP_MATIN'
    TYPE_DEMI_CP_APREM = 'DEMI_CP_APREM'
    TYPE_RTT = 'RTT'
    TYPE_RECUP = 'RECUP'
    TYPE_DEMI_RECUP = 'DEMI_RECUP'
    TYPE_FORMATION = 'FORMATION'
    TYPE_FERIE = 'FERIE'

    TYPE_CHOICES = [
        (TYPE_TRAVAILLE, 'Travaillé'),
        (TYPE_CP, 'Congé Payé'),
        (TYPE_DEMI_CP_MATIN, 'Demi CP matin'),
        (TYPE_DEMI_CP_APREM, 'Demi CP après-midi'),
        (TYPE_RTT, 'RTT'),
        (TYPE_RECUP, 'Récupération'),
        (TYPE_DEMI_RECUP, 'Demi Récupération'),
        (TYPE_FORMATION, 'Formation'),
        (TYPE_FERIE, 'Férié'),
    ]

    date = models.DateField(unique=True)
    heure_debut_matin = models.TimeField(null=True, blank=True)
    heure_fin_matin = models.TimeField(null=True, blank=True)
    heure_debut_aprem = models.TimeField(null=True, blank=True)
    heure_fin_soir = models.TimeField(null=True, blank=True)
    type_jour = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_TRAVAILLE)
    est_teletravail = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Journée de travail'
        ordering = ['date']

    def __str__(self):
        return f'{self.date} - {self.get_type_jour_display()}'

    def clean(self):
        if self.date and self.date.weekday() == 6:
            raise ValidationError({'date': "Impossible de saisir une journée un dimanche."})

    PAUSE_MIDI_MIN = 45  # minutes

    def pause_midi_minutes(self):
        """Durée réelle de la pause midi en minutes (None si non applicable)."""
        if self.heure_fin_matin and self.heure_debut_aprem:
            fin = self.heure_fin_matin.hour * 60 + self.heure_fin_matin.minute
            debut = self.heure_debut_aprem.hour * 60 + self.heure_debut_aprem.minute
            return debut - fin
        return None

    def pause_ajustee(self):
        """True si la règle des 45 mn minimum a été appliquée."""
        pause = self.pause_midi_minutes()
        return pause is not None and pause < self.PAUSE_MIDI_MIN

    def temps_travaille_heures(self):
        matin = Decimal('0')
        aprem = Decimal('0')

        if self.heure_debut_matin and self.heure_fin_matin:
            debut = self.heure_debut_matin.hour * 60 + self.heure_debut_matin.minute
            fin = self.heure_fin_matin.hour * 60 + self.heure_fin_matin.minute
            matin = Decimal(str((fin - debut) / 60))

        if self.heure_debut_aprem and self.heure_fin_soir:
            debut = self.heure_debut_aprem.hour * 60 + self.heure_debut_aprem.minute
            fin = self.heure_fin_soir.hour * 60 + self.heure_fin_soir.minute
            aprem = Decimal(str((fin - debut) / 60))

        total = matin + aprem

        # Règle : pause midi minimum 45 mn — on déduit l'écart si la pause est inférieure
        pause = self.pause_midi_minutes()
        if pause is not None and pause < self.PAUSE_MIDI_MIN:
            deduction = Decimal(str((self.PAUSE_MIDI_MIN - pause) / 60))
            total -= deduction

        return max(total, Decimal('0'))

    def ecart_heures(self, contract=None):
        if self.type_jour in [self.TYPE_CP, self.TYPE_RTT, self.TYPE_FERIE]:
            return Decimal('0')
        if contract is None:
            contract = Contract.objects.first()
        if contract is None:
            return Decimal('0')
        contractuel = contract.heures_contractuelles_par_jour

        # Récupération journée entière : débite le compteur d'un jour contractuel
        if self.type_jour == self.TYPE_RECUP:
            return -contractuel

        # Demi-récupération : débite contractuel/2 (récup) + écart sur la demi-journée travaillée
        # Net = temps_travaille - contractuel/2 (récup) - contractuel/2 (contractuel travaillé)
        #     = temps_travaille - contractuel
        if self.type_jour == self.TYPE_DEMI_RECUP:
            return self.temps_travaille_heures() - contractuel

        if self.type_jour in [self.TYPE_DEMI_CP_MATIN, self.TYPE_DEMI_CP_APREM]:
            contractuel = contractuel / 2
        return self.temps_travaille_heures() - contractuel


class WeeklySummary(models.Model):
    semaine = models.DateField(unique=True)
    total_heures_travaillees = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))
    ecart_heures = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))
    report_precedent = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))
    total_semaine_heures_plus_moins = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))

    class Meta:
        verbose_name = 'Résumé hebdomadaire'
        ordering = ['semaine']

    def __str__(self):
        return f'Semaine du {self.semaine}'


class ReportInitial(models.Model):
    """Solde de départ forcé pour un mois donné. Prioritaire sur le calcul automatique."""
    annee = models.PositiveSmallIntegerField()
    mois  = models.PositiveSmallIntegerField()
    solde = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        verbose_name = 'Report initial mensuel'
        unique_together = [('annee', 'mois')]
        ordering = ['annee', 'mois']

    def __str__(self):
        return f'Report {self.mois:02d}/{self.annee} = {self.solde}h'
