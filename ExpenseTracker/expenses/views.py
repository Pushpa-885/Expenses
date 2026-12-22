import csv
import json
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    EditTransactionForm,
    ExpenseForm,
    IncomeForm,
    ProfileForm,
    RegisterForm,
    TransactionFilterForm,
)
from .models import Category, Transaction


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "home.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready. Welcome!")
        return redirect("dashboard")
    return render(request, "register.html", {"form": form})


def _owned_transactions(user):
    return Transaction.objects.filter(user=user).select_related("category")


@login_required
def dashboard(request):
    transactions = _owned_transactions(request.user)
    today = timezone.localdate()
    month_start = today.replace(day=1)
    month_transactions = transactions.filter(date__gte=month_start, date__lte=today)
    totals = transactions.aggregate(
        income=Sum("amount", filter=Q(transaction_type=Transaction.Type.INCOME)),
        expenses=Sum("amount", filter=Q(transaction_type=Transaction.Type.EXPENSE)),
    )
    income = totals["income"] or Decimal("0.00")
    expenses = totals["expenses"] or Decimal("0.00")
    monthly_expenses = (
        month_transactions.filter(transaction_type=Transaction.Type.EXPENSE)
        .aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )

    category_rows = list(
        month_transactions.filter(transaction_type=Transaction.Type.EXPENSE)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    month_names = []
    month_income = []
    month_expense = []
    for offset in range(5, -1, -1):
        month_date = (month_start - timedelta(days=offset * 28)).replace(day=1)
        next_month = (
            month_date.replace(year=month_date.year + 1, month=1)
            if month_date.month == 12
            else month_date.replace(month=month_date.month + 1)
        )
        month_data = transactions.filter(date__gte=month_date, date__lt=next_month)
        month_names.append(month_date.strftime("%b"))
        month_income.append(
            float(
                month_data.filter(transaction_type=Transaction.Type.INCOME)
                .aggregate(total=Sum("amount"))["total"]
                or 0
            )
        )
        month_expense.append(
            float(
                month_data.filter(transaction_type=Transaction.Type.EXPENSE)
                .aggregate(total=Sum("amount"))["total"]
                or 0
            )
        )

    category_palette = ["#7952A0", "#C8A2E8", "#F8C8DC", "#B4789A", "#9A76B5", "#E6D6F5", "#DA8FAF", "#A18591", "#D9B6D0"]
    context = {
        "income": income,
        "expenses": expenses,
        "balance": income - expenses,
        "transaction_count": transactions.count(),
        "monthly_expenses": monthly_expenses,
        "recent_transactions": transactions[:6],
        "category_names_json": json.dumps([row["category__name"] for row in category_rows]),
        "category_values_json": json.dumps([float(row["total"]) for row in category_rows]),
        "category_colors_json": json.dumps(category_palette[: max(len(category_rows), 1)]),
        "month_names_json": json.dumps(month_names),
        "month_income_json": json.dumps(month_income),
        "month_expense_json": json.dumps(month_expense),
    }
    return render(request, "dashboard.html", context)


@login_required
def add_expense(request):
    form = ExpenseForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Expense saved.")
        return redirect("transactions")
    return render(request, "add_expense.html", {"form": form})


@login_required
def add_income(request):
    form = IncomeForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Income saved.")
        return redirect("transactions")
    return render(request, "add_income.html", {"form": form})


@login_required
def transactions(request):
    items = _owned_transactions(request.user)
    filter_form = TransactionFilterForm(request.GET or None)
    if filter_form.is_valid():
        filters = filter_form.cleaned_data
        query = filters["q"].strip()
    else:
        filters = {}
        query = ""
    if query:
        items = items.filter(
            Q(title__icontains=query)
            | Q(category__name__icontains=query)
            | Q(description__icontains=query)
        )
    if filters.get("type"):
        items = items.filter(transaction_type=filters["type"])
    if filters.get("category"):
        items = items.filter(category=filters["category"])
    if filters.get("date_from"):
        items = items.filter(date__gte=filters["date_from"])
    if filters.get("date_to"):
        items = items.filter(date__lte=filters["date_to"])
    return render(
        request,
        "transactions.html",
        {
            "transactions": items,
            "filter_form": filter_form,
        },
    )


@login_required
def edit_transaction(request, pk):
    transaction = get_object_or_404(_owned_transactions(request.user), pk=pk)
    form = EditTransactionForm(
        request.POST or None, instance=transaction, user=request.user
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Transaction updated.")
        return redirect("transactions")
    return render(
        request,
        "edit_transaction.html",
        {"form": form, "transaction": transaction},
    )


@login_required
def delete_transaction(request, pk):
    transaction = get_object_or_404(_owned_transactions(request.user), pk=pk)
    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Transaction deleted.")
        return redirect("transactions")
    return render(
        request, "delete_transaction.html", {"transaction": transaction}
    )


@login_required
def reports(request):
    items = _owned_transactions(request.user)
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    expense_items = items.filter(transaction_type=Transaction.Type.EXPENSE)
    income_items = items.filter(transaction_type=Transaction.Type.INCOME)
    def sum_amount(queryset):
        return queryset.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    category_rows = list(
        expense_items.filter(date__gte=month_start, date__lte=today)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    return render(
        request,
        "reports.html",
        {
            "daily_expenses": sum_amount(expense_items.filter(date=today)),
            "weekly_expenses": sum_amount(
                expense_items.filter(date__gte=week_start, date__lte=today)
            ),
            "monthly_expenses": sum_amount(
                expense_items.filter(date__gte=month_start, date__lte=today)
            ),
            "total_income": sum_amount(income_items),
            "total_expenses": sum_amount(expense_items),
            "balance": sum_amount(income_items) - sum_amount(expense_items),
            "category_rows": category_rows,
        },
    )


@login_required
def download_report(request):
    items = _owned_transactions(request.user).order_by("date", "created_at")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="my-expense-report.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(
        ["Transaction Name", "Category", "Amount", "Type", "Date", "Payment Method", "Description"]
    )
    for item in items:
        writer.writerow(
            [
                item.title,
                item.category.name,
                item.amount,
                item.get_transaction_type_display(),
                item.date.isoformat(),
                item.get_payment_method_display(),
                item.description,
            ]
        )
    return response


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile was updated.")
        return redirect("profile")
    return render(request, "profile.html", {"form": form})
