from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Transaction


class ExpenseTrackerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="alex", password="Safe-test-password-42"
        )
        self.other_user = User.objects.create_user(
            username="sam", password="Safe-test-password-42"
        )
        self.food = Category.objects.get(name="Food", transaction_type="expense")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            response, f"{reverse('login')}?next={reverse('dashboard')}"
        )

    def test_dashboard_only_totals_and_lists_current_users_transactions(self):
        Transaction.objects.create(
            user=self.user,
            title="Lunch",
            amount=Decimal("12.50"),
            transaction_type="expense",
            category=self.food,
            date=date.today(),
        )
        Transaction.objects.create(
            user=self.other_user,
            title="Private purchase",
            amount=Decimal("500.00"),
            transaction_type="expense",
            category=self.food,
            date=date.today(),
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "12.50")
        self.assertNotContains(response, "Private purchase")
        self.assertEqual(response.context["expenses"], Decimal("12.50"))

    def test_expense_form_rejects_zero_and_negative_amounts(self):
        self.client.force_login(self.user)
        for amount in ("0", "-2"):
            response = self.client.post(
                reverse("add_expense"),
                {
                    "title": "Invalid expense",
                    "amount": amount,
                    "category": self.food.pk,
                    "date": date.today().isoformat(),
                    "payment_method": "cash",
                    "description": "",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertFalse(
                Transaction.objects.filter(title="Invalid expense").exists()
            )

    def test_valid_expense_is_saved_to_the_signed_in_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("add_expense"),
            {
                "title": "Bookshop",
                "amount": "24.95",
                "category": self.food.pk,
                "date": date.today().isoformat(),
                "payment_method": "card",
                "description": "A little treat",
            },
        )
        self.assertRedirects(response, reverse("transactions"))
        transaction = Transaction.objects.get(title="Bookshop")
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.amount, Decimal("24.95"))

    def test_user_cannot_edit_another_users_transaction(self):
        transaction = Transaction.objects.create(
            user=self.other_user,
            title="Private purchase",
            amount=Decimal("30.00"),
            transaction_type="expense",
            category=self.food,
            date=date.today(),
        )
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("edit_transaction", args=[transaction.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_csv_report_contains_only_current_users_transactions(self):
        Transaction.objects.create(
            user=self.user,
            title="My lunch",
            amount=Decimal("12.50"),
            transaction_type="expense",
            category=self.food,
            date=date.today(),
        )
        Transaction.objects.create(
            user=self.other_user,
            title="Private purchase",
            amount=Decimal("500.00"),
            transaction_type="expense",
            category=self.food,
            date=date.today(),
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("download_report"))
        self.assertContains(response, "My lunch")
        self.assertNotContains(response, "Private purchase")

    def test_registration_creates_and_logs_in_a_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newmember",
                "email": "member@example.com",
                "password1": "Safe-test-password-42",
                "password2": "Safe-test-password-42",
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(
            User.objects.filter(username="newmember").exists()
        )
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_income_form_uses_seeded_source_as_transaction_name(self):
        self.client.force_login(self.user)
        salary = Category.objects.get(name="Salary", transaction_type="income")
        response = self.client.post(
            reverse("add_income"),
            {
                "amount": "1200.00",
                "category": salary.pk,
                "date": date.today().isoformat(),
                "description": "Monthly pay",
            },
        )
        self.assertRedirects(response, reverse("transactions"))
        transaction = Transaction.objects.get(user=self.user)
        self.assertEqual(transaction.transaction_type, "income")
        self.assertEqual(transaction.title, "Salary")

    def test_invalid_date_filter_returns_a_form_error_without_crashing(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("transactions"), {"date_from": "not-a-date"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid date")

    def test_signed_in_pages_render(self):
        self.client.force_login(self.user)
        for name in (
            "dashboard",
            "add_expense",
            "add_income",
            "transactions",
            "reports",
            "profile",
        ):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
