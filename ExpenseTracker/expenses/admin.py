from django.contrib import admin

from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "transaction_type")
    list_filter = ("transaction_type",)
    search_fields = ("name",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "amount", "transaction_type", "category", "date")
    list_filter = ("transaction_type", "category", "payment_method", "date")
    search_fields = ("title", "description", "user__username")
    date_hierarchy = "date"
