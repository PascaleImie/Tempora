from django.contrib import admin
from .models import Contract, WorkDay, WeeklySummary

admin.site.register(Contract)
admin.site.register(WorkDay)
admin.site.register(WeeklySummary)
