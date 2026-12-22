from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Category, Transaction


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email"]


class TransactionFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=100)
    type = forms.ChoiceField(
        required=False,
        choices=[("", "All types"), *Transaction.Type.choices],
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
    )
    date_from = forms.DateField(required=False, input_formats=["%Y-%m-%d"])
    date_to = forms.DateField(required=False, input_formats=["%Y-%m-%d"])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.all()
        self.fields["q"].widget.attrs.update(
            {"class": "filter-query", "placeholder": "Search name, category or notes"}
        )
        self.fields["type"].widget.attrs.update({"class": "form-select"})
        self.fields["category"].widget.attrs.update({"class": "form-select"})
        self.fields["date_from"].widget = forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        )
        self.fields["date_to"].widget = forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        )

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")
        if date_from and date_to and date_from > date_to:
            self.add_error("date_to", "The end date must be on or after the start date.")
        return cleaned_data


class TransactionForm(forms.ModelForm):
    transaction_type = Transaction.Type.EXPENSE

    class Meta:
        model = Transaction
        fields = ["title", "amount", "category", "date", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "amount": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
        }

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(
            transaction_type=self.transaction_type
        )

    def save(self, commit=True):
        transaction = super().save(commit=False)
        transaction.user = self.user
        transaction.transaction_type = self.transaction_type
        if self.transaction_type == Transaction.Type.INCOME:
            transaction.title = transaction.category.name
            transaction.payment_method = Transaction.PaymentMethod.OTHER
        if commit:
            transaction.save()
            self.save_m2m()
        return transaction


class ExpenseForm(TransactionForm):
    transaction_type = Transaction.Type.EXPENSE

    class Meta(TransactionForm.Meta):
        fields = [
            "title",
            "amount",
            "category",
            "date",
            "payment_method",
            "description",
        ]


class IncomeForm(TransactionForm):
    transaction_type = Transaction.Type.INCOME

    class Meta(TransactionForm.Meta):
        fields = ["amount", "category", "date", "description"]
        labels = {"category": "Income source"}


class EditTransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = [
            "title",
            "amount",
            "category",
            "date",
            "payment_method",
            "description",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "amount": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(
            transaction_type=self.instance.transaction_type
        )
