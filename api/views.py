from datetime import date, timedelta
from decimal import Decimal

from django.shortcuts import render
from django.http import FileResponse
from django.conf import settings
import os
from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.decorators import action

from .models import Contract, WorkDay, WeeklySummary, ReportInitial
from .serializers import ContractSerializer, WorkDaySerializer, WeeklySummarySerializer, ReportInitialSerializer
from .services import (
    get_monday, compute_weekly_summary, recompute_from_week,
    get_cumul_heures, count_tickets_restaurant, get_monthly_report,
    get_compteur_mensuel, get_quota_recup_hv,
)


class ContractViewSet(viewsets.ModelViewSet):
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer

    @action(detail=False, methods=['get', 'put', 'patch'])
    def current(self, request):
        contract = Contract.objects.first()
        if contract is None:
            contract = Contract.objects.create()
        if request.method == 'GET':
            return Response(ContractSerializer(contract).data)
        serializer = ContractSerializer(contract, data=request.data, partial=(request.method == 'PATCH'))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class WorkDayViewSet(viewsets.ModelViewSet):
    queryset = WorkDay.objects.all()
    serializer_class = WorkDaySerializer

    def get_queryset(self):
        qs = super().get_queryset().exclude(date__week_day=1)  # 1 = dimanche (format Django)
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        week = self.request.query_params.get('week')
        if week:
            monday = date.fromisoformat(week)
            friday = monday + timedelta(days=4)
            qs = qs.filter(date__gte=monday, date__lte=friday)
        elif year and month:
            qs = qs.filter(date__year=int(year), date__month=int(month))
        elif year:
            qs = qs.filter(date__year=int(year))
        return qs

    def perform_create(self, serializer):
        instance = serializer.save()
        monday = get_monday(instance.date)
        recompute_from_week(monday)

    def perform_update(self, serializer):
        instance = serializer.save()
        monday = get_monday(instance.date)
        recompute_from_week(monday)

    def perform_destroy(self, instance):
        monday = get_monday(instance.date)
        instance.delete()
        recompute_from_week(monday)


class WeeklySummaryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WeeklySummary.objects.all()
    serializer_class = WeeklySummarySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        year = self.request.query_params.get('year')
        if year:
            qs = qs.filter(semaine__year=int(year))
        return qs


class ReportInitialViewSet(viewsets.ModelViewSet):
    queryset = ReportInitial.objects.all()
    serializer_class = ReportInitialSerializer

    @action(detail=False, methods=['get', 'put', 'patch', 'delete'])
    def par_mois(self, request):
        annee = request.query_params.get('annee') or request.data.get('annee')
        mois  = request.query_params.get('mois')  or request.data.get('mois')
        if not annee or not mois:
            return Response({'detail': 'Paramètres annee et mois requis.'}, status=status.HTTP_400_BAD_REQUEST)
        annee, mois = int(annee), int(mois)

        if request.method == 'DELETE':
            ReportInitial.objects.filter(annee=annee, mois=mois).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        instance = ReportInitial.objects.filter(annee=annee, mois=mois).first()
        if request.method == 'GET':
            if not instance:
                return Response({'annee': annee, 'mois': mois, 'solde': None})
            return Response(ReportInitialSerializer(instance).data)

        serializer = ReportInitialSerializer(instance, data=request.data, partial=(request.method == 'PATCH'))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def dashboard(request):
    today = date.today()
    monday = get_monday(today)
    compute_weekly_summary(monday)

    contract = Contract.objects.first()
    week_days = []
    for i in range(5):
        d = monday + timedelta(days=i)
        try:
            wd = WorkDay.objects.get(date=d)
            day_data = WorkDaySerializer(wd).data
        except WorkDay.DoesNotExist:
            day_data = {
                'id': None,
                'date': str(d),
                'type_jour': None,
                'heure_debut_matin': None,
                'heure_fin_matin': None,
                'heure_debut_aprem': None,
                'heure_fin_soir': None,
                'est_teletravail': False,
                'temps_travaille': 0,
                'ecart': 0,
            }
        week_days.append(day_data)

    try:
        summary = WeeklySummary.objects.get(semaine=monday)
        summary_data = WeeklySummarySerializer(summary).data
    except WeeklySummary.DoesNotExist:
        summary_data = {}

    cumul    = get_cumul_heures(today)
    tickets  = count_tickets_restaurant(today.year, today.month)
    compteur = get_compteur_mensuel(today.year, today.month, today)
    quota_hv = get_quota_recup_hv(today.year, today)

    return Response({
        'today': str(today),
        'monday': str(monday),
        'week_days': week_days,
        'summary': summary_data,
        'contract': ContractSerializer(contract).data if contract else {},
        'cumul_heures': float(cumul),
        'tickets_restaurant_mois': tickets,
        'compteur_mensuel': compteur,
        'quota_recup_hv': quota_hv,
    })


@api_view(['GET'])
def week_view(request):
    week_str = request.query_params.get('week')
    if week_str:
        monday = date.fromisoformat(week_str)
    else:
        monday = get_monday(date.today())

    compute_weekly_summary(monday)
    contract = Contract.objects.first()

    week_days = []
    for i in range(5):
        d = monday + timedelta(days=i)
        try:
            wd = WorkDay.objects.get(date=d)
            day_data = WorkDaySerializer(wd).data
        except WorkDay.DoesNotExist:
            day_data = {
                'id': None,
                'date': str(d),
                'type_jour': None,
                'heure_debut_matin': None,
                'heure_fin_matin': None,
                'heure_debut_aprem': None,
                'heure_fin_soir': None,
                'est_teletravail': False,
                'temps_travaille': 0,
                'ecart': 0,
            }
        week_days.append(day_data)

    try:
        summary = WeeklySummary.objects.get(semaine=monday)
        summary_data = WeeklySummarySerializer(summary).data
    except WeeklySummary.DoesNotExist:
        summary_data = {
            'semaine': str(monday),
            'total_heures_travaillees': 0,
            'ecart_heures': 0,
            'report_precedent': 0,
            'total_semaine_heures_plus_moins': 0,
        }

    contractuel_hebdo = Decimal('0')
    if contract:
        for i in range(5):
            d = monday + timedelta(days=i)
            try:
                wd = WorkDay.objects.get(date=d)
                if wd.type_jour in [WorkDay.TYPE_DEMI_CP_MATIN, WorkDay.TYPE_DEMI_CP_APREM, WorkDay.TYPE_DEMI_RECUP]:
                    contractuel_hebdo += contract.heures_contractuelles_par_jour / 2
                elif wd.type_jour not in [WorkDay.TYPE_CP, WorkDay.TYPE_FERIE, WorkDay.TYPE_RTT, WorkDay.TYPE_RECUP]:
                    contractuel_hebdo += contract.heures_contractuelles_par_jour
            except WorkDay.DoesNotExist:
                contractuel_hebdo += contract.heures_contractuelles_par_jour

    return Response({
        'monday': str(monday),
        'week_days': week_days,
        'summary': summary_data,
        'contractuel_hebdo': float(contractuel_hebdo),
        'contract': ContractSerializer(contract).data if contract else {},
    })


@api_view(['GET'])
def monthly_report(request):
    today = date.today()
    year = int(request.query_params.get('year', today.year))
    month = int(request.query_params.get('month', today.month))
    report = get_monthly_report(year, month)
    report['compteur_mensuel'] = get_compteur_mensuel(year, month)
    return Response(report)


def index(request):
    dist = os.path.join(settings.BASE_DIR, 'frontend', 'dist', 'index.html')
    if os.path.exists(dist):
        return FileResponse(open(dist, 'rb'), content_type='text/html; charset=utf-8')
    # Fallback : ancien fichier monolithique (dev sans build Vite)
    legacy = os.path.join(settings.BASE_DIR, 'templates', 'index.html')
    return FileResponse(open(legacy, 'rb'), content_type='text/html; charset=utf-8')
