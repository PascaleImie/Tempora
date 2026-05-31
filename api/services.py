"""Business logic for Tempora."""
from datetime import date, timedelta
from decimal import Decimal
from .models import Contract, WorkDay, WeeklySummary, ReportInitial

PLAFOND_MENSUEL = Decimal('8')

# Limites récupération Horaires Variables (en demi-journées)
RECUP_HV_ANNUEL_DJ   = Decimal('11')   # 5.5 jours = 11 demi-journées
RECUP_HV_TRIM_DJ     = Decimal('3')    # 1.5 jours = 3 demi-journées
RECUP_HV_BIMESTRE_DJ = Decimal('2')    # 2 demi-journées par bimestre
BIMESTRE_EXCLU = 4                     # bimestre juillet/août (mois 7-8)


def get_monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def get_last_friday(monday: date) -> date:
    """Return the Friday of the week starting on monday."""
    return monday + timedelta(days=4)


def _apply_plafond_mensuel(report: Decimal, prev_monday: date, current_monday: date) -> Decimal:
    """
    Cap the carry-over at PLAFOND_MENSUEL when crossing a month boundary.
    The cap applies only on the positive side: excess hours above 8h are lost.
    Negative balances carry over unchanged.
    """
    prev_friday = get_last_friday(prev_monday)
    # Transition crosses month boundary if the Friday of the previous week
    # and the Monday of the current week are in different months.
    if prev_friday.month != current_monday.month:
        return min(report, PLAFOND_MENSUEL)
    return report


def compute_weekly_summary(monday: date) -> WeeklySummary:
    contract = Contract.objects.first()
    if contract is None:
        contract = Contract.objects.create()

    summary, _ = WeeklySummary.objects.get_or_create(semaine=monday)

    prev_monday = monday - timedelta(weeks=1)
    try:
        prev_summary = WeeklySummary.objects.get(semaine=prev_monday)
        raw_report = prev_summary.total_semaine_heures_plus_moins
        report = _apply_plafond_mensuel(raw_report, prev_monday, monday)
    except WeeklySummary.DoesNotExist:
        report = Decimal('0')

    total_travaille = Decimal('0')
    total_ecart = Decimal('0')

    for i in range(5):
        day_date = monday + timedelta(days=i)
        try:
            wd = WorkDay.objects.get(date=day_date)
            total_travaille += wd.temps_travaille_heures()
            total_ecart += wd.ecart_heures(contract)
        except WorkDay.DoesNotExist:
            pass

    summary.total_heures_travaillees = total_travaille
    summary.ecart_heures = total_ecart
    summary.report_precedent = report
    summary.total_semaine_heures_plus_moins = report + total_ecart
    summary.save()
    return summary


def recompute_from_week(monday: date):
    today_monday = get_monday(date.today())
    current = monday
    while current <= today_monday + timedelta(weeks=1):
        compute_weekly_summary(current)
        current += timedelta(weeks=1)


def get_cumul_heures(as_of: date = None) -> Decimal:
    if as_of is None:
        as_of = date.today()
    monday = get_monday(as_of)
    try:
        summary = WeeklySummary.objects.get(semaine=monday)
        return summary.total_semaine_heures_plus_moins
    except WeeklySummary.DoesNotExist:
        compute_weekly_summary(monday)
        try:
            return WeeklySummary.objects.get(semaine=monday).total_semaine_heures_plus_moins
        except WeeklySummary.DoesNotExist:
            return Decimal('0')


def count_tickets_restaurant(year: int, month: int) -> int:
    return WorkDay.objects.filter(
        date__year=year,
        date__month=month,
        est_teletravail=True,
        type_jour__in=[
            WorkDay.TYPE_TRAVAILLE,
            WorkDay.TYPE_DEMI_CP_MATIN,
            WorkDay.TYPE_DEMI_CP_APREM,
            WorkDay.TYPE_DEMI_RECUP,
            WorkDay.TYPE_FORMATION,
        ]
    ).count()


def get_bimestre(month: int) -> int:
    """Retourne le numéro de bimestre (1-6) pour un mois donné."""
    return (month - 1) // 2 + 1


def is_bimestre_exclu(month: int) -> bool:
    """Juillet (7) et août (8) = bimestre 4, exclu pour les récup HV."""
    return get_bimestre(month) == BIMESTRE_EXCLU


def get_trimestre(month: int) -> int:
    return (month - 1) // 3 + 1


def _count_recup_dj(qs, exclude_id=None) -> Decimal:
    """Compte les récupérations HV en demi-journées depuis un queryset."""
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    total = Decimal('0')
    for wd in qs.filter(type_jour__in=[WorkDay.TYPE_RECUP, WorkDay.TYPE_DEMI_RECUP]):
        total += Decimal('2') if wd.type_jour == WorkDay.TYPE_RECUP else Decimal('1')
    return total


def _count_recup_entries(qs, exclude_id=None) -> int:
    """Compte le nombre d'entrées récupération (RECUP ou DEMI_RECUP), indépendamment du type."""
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    return qs.filter(type_jour__in=[WorkDay.TYPE_RECUP, WorkDay.TYPE_DEMI_RECUP]).count()


def get_quota_recup_hv(year: int, ref_date: date, exclude_id=None) -> dict:
    """
    Calcule l'utilisation et les restes des quotas de récupération HV.
    exclude_id : id d'une journée à exclure du décompte (utile lors d'une édition).
    """
    trimestre = get_trimestre(ref_date.month)
    bimestre  = get_bimestre(ref_date.month)

    # Bornes du trimestre courant
    trim_start_month = (trimestre - 1) * 3 + 1
    trim_end_month   = trim_start_month + 2

    # Bornes du bimestre courant
    bim_start_month = (bimestre - 1) * 2 + 1
    bim_end_month   = bim_start_month + 1

    base = WorkDay.objects.filter(date__year=year)
    base_mois = base.filter(date__month=ref_date.month)

    used_annee     = _count_recup_dj(base, exclude_id)
    used_trimestre = _count_recup_dj(
        base.filter(date__month__gte=trim_start_month, date__month__lte=trim_end_month),
        exclude_id,
    )
    used_bimestre = _count_recup_dj(
        base.filter(date__month__gte=bim_start_month, date__month__lte=bim_end_month),
        exclude_id,
    )
    used_mois_entries = _count_recup_entries(base_mois, exclude_id)

    def dj_to_jours(dj): return float(dj / 2)

    peut_poser_ce_mois = (
        not is_bimestre_exclu(ref_date.month)
        and used_mois_entries == 0
        and max(RECUP_HV_BIMESTRE_DJ - used_bimestre, Decimal('0')) > 0
        and max(RECUP_HV_TRIM_DJ     - used_trimestre, Decimal('0')) > 0
        and max(RECUP_HV_ANNUEL_DJ   - used_annee,     Decimal('0')) > 0
    )

    return {
        'annee':  year,
        'trimestre': trimestre,
        'bimestre':  bimestre,
        'bimestre_exclu': is_bimestre_exclu(ref_date.month),

        # mensuel
        'utilise_mois_entries': used_mois_entries,
        'peut_poser_ce_mois':   peut_poser_ce_mois,

        # utilisé
        'utilise_annee_dj':      float(used_annee),
        'utilise_trimestre_dj':  float(used_trimestre),
        'utilise_bimestre_dj':   float(used_bimestre),

        # reste
        'reste_annee_dj':        float(max(RECUP_HV_ANNUEL_DJ    - used_annee,     Decimal('0'))),
        'reste_trimestre_dj':    float(max(RECUP_HV_TRIM_DJ      - used_trimestre, Decimal('0'))),
        'reste_bimestre_dj':     float(max(RECUP_HV_BIMESTRE_DJ  - used_bimestre,  Decimal('0'))),

        # en jours (pour affichage)
        'utilise_annee_j':       dj_to_jours(used_annee),
        'utilise_trimestre_j':   dj_to_jours(used_trimestre),
        'utilise_bimestre_j':    dj_to_jours(used_bimestre),
        'reste_annee_j':         dj_to_jours(max(RECUP_HV_ANNUEL_DJ    - used_annee,     Decimal('0'))),
        'reste_trimestre_j':     dj_to_jours(max(RECUP_HV_TRIM_DJ      - used_trimestre, Decimal('0'))),
        'reste_bimestre_j':      dj_to_jours(max(RECUP_HV_BIMESTRE_DJ  - used_bimestre,  Decimal('0'))),

        # plafonds
        'plafond_annuel_j':      float(RECUP_HV_ANNUEL_DJ / 2),
        'plafond_trimestriel_j': float(RECUP_HV_TRIM_DJ / 2),
        'plafond_bimestriel_dj': float(RECUP_HV_BIMESTRE_DJ),
    }


def get_report_debut_mois(year: int, month: int) -> Decimal:
    """
    Carry-over entering month M.
    Priority: manual override (ReportInitial) → else capped balance from end of M-1.
    """
    try:
        override = ReportInitial.objects.get(annee=year, mois=month)
        return override.solde
    except ReportInitial.DoesNotExist:
        pass

    if month == 1:
        prev_year, prev_month = year - 1, 12
    else:
        prev_year, prev_month = year, month - 1

    fin = get_solde_fin_mois(prev_year, prev_month)
    return min(Decimal(str(fin['solde_fin_mois'])), PLAFOND_MENSUEL)


def get_compteur_mensuel(year: int, month: int, as_of: date = None) -> dict:
    """
    Running credit/debit counter for a given month.

    compteur = report_debut_mois + sum(ecarts journaliers du mois jusqu'à as_of)
    """
    from calendar import monthrange

    if as_of is None:
        as_of = date.today()

    contract = Contract.objects.first()
    report = get_report_debut_mois(year, month)

    last_day_of_month = date(year, month, monthrange(year, month)[1])
    limit = min(as_of, last_day_of_month)

    workdays = WorkDay.objects.filter(
        date__year=year,
        date__month=month,
        date__lte=limit,
    ).exclude(date__week_day=1)

    ecart_mois = Decimal('0')
    for wd in workdays:
        ecart_mois += wd.ecart_heures(contract)

    compteur = report + ecart_mois
    marge = PLAFOND_MENSUEL - compteur

    return {
        'report_debut_mois': float(report),
        'ecart_mois_courant': float(ecart_mois),
        'compteur_actuel': float(compteur),
        'plafond': float(PLAFOND_MENSUEL),
        'marge_avant_plafond': float(marge),
        'depasse_plafond': compteur > PLAFOND_MENSUEL,
    }


def get_solde_fin_mois(year: int, month: int) -> dict:
    """
    Compute the end-of-month balance and the amount lost due to the 8h cap.
    The 'end of month' is the WeeklySummary of the last week whose Friday falls in this month.
    """
    from calendar import monthrange
    last_day = date(year, month, monthrange(year, month)[1])

    # Find the last monday whose friday is still within the month
    # i.e. walk backwards from last_day to find the most recent Friday, then its Monday
    last_friday = last_day
    while last_friday.weekday() != 4:  # 4 = Friday
        last_friday -= timedelta(days=1)
    last_monday = last_friday - timedelta(days=4)

    try:
        summary = WeeklySummary.objects.get(semaine=last_monday)
        solde_brut = summary.total_semaine_heures_plus_moins
    except WeeklySummary.DoesNotExist:
        solde_brut = Decimal('0')

    solde_plafonne = min(solde_brut, PLAFOND_MENSUEL)
    heures_perdues = max(solde_brut - PLAFOND_MENSUEL, Decimal('0'))

    return {
        'solde_fin_mois': float(solde_brut),
        'solde_reporte': float(solde_plafonne),
        'heures_perdues': float(heures_perdues),
        'plafond': float(PLAFOND_MENSUEL),
    }


def get_monthly_report(year: int, month: int) -> dict:
    contract = Contract.objects.first()

    workdays = WorkDay.objects.filter(date__year=year, date__month=month)

    total_heures = Decimal('0')
    jours_cp = 0
    jours_rtt = 0
    jours_recup = 0
    cumul_ecart = Decimal('0')
    heures_sup_8h = Decimal('0')

    for wd in workdays:
        h = wd.temps_travaille_heures()
        total_heures += h
        if contract:
            cumul_ecart += wd.ecart_heures(contract)
        if h > Decimal('8'):
            heures_sup_8h += h - Decimal('8')
        if wd.type_jour == WorkDay.TYPE_CP:
            jours_cp += 1
        elif wd.type_jour in [WorkDay.TYPE_DEMI_CP_MATIN, WorkDay.TYPE_DEMI_CP_APREM]:
            jours_cp += 0.5
        elif wd.type_jour == WorkDay.TYPE_RTT:
            jours_rtt += 1
        elif wd.type_jour == WorkDay.TYPE_RECUP:
            jours_recup += 1
        elif wd.type_jour == WorkDay.TYPE_DEMI_RECUP:
            jours_recup += 0.5

    fin_mois = get_solde_fin_mois(year, month)

    return {
        'annee': year,
        'mois': month,
        'total_heures_travaillees': float(total_heures),
        'jours_cp': jours_cp,
        'jours_rtt': jours_rtt,
        'jours_recup': jours_recup,
        'cumul_ecart': float(cumul_ecart),
        'heures_sup_8h': float(heures_sup_8h),
        'tickets_restaurant': count_tickets_restaurant(year, month),
        **fin_mois,
    }
