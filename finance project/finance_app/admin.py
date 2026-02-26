from django.contrib import admin
from .models import UserProfile, Transaction, FinancialInsight

admin.site.register(UserProfile)
admin.site.register(Transaction)
admin.site.register(FinancialInsight)
