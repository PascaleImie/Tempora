from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'contracts', views.ContractViewSet)
router.register(r'workdays', views.WorkDayViewSet)
router.register(r'weekly-summaries', views.WeeklySummaryViewSet)
router.register(r'reports-initiaux', views.ReportInitialViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('week/', views.week_view, name='week'),
    path('monthly-report/', views.monthly_report, name='monthly-report'),
]
