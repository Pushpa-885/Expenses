from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("expenses/add/", views.add_expense, name="add_expense"),
    path("income/add/", views.add_income, name="add_income"),
    path("transactions/", views.transactions, name="transactions"),
    path("transactions/<int:pk>/edit/", views.edit_transaction, name="edit_transaction"),
    path(
        "transactions/<int:pk>/delete/",
        views.delete_transaction,
        name="delete_transaction",
    ),
    path("reports/", views.reports, name="reports"),
    path("reports/download/", views.download_report, name="download_report"),
    path("profile/", views.profile, name="profile"),
]
