"""URLs de cuentas (login único y selector de comunidad)."""

from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", LogoutView.as_view(next_page="accounts:login"), name="logout"),
    path("select-condominio/", views.select_condominio, name="select_condominio"),
]
