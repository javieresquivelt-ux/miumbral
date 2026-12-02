"""URLs del núcleo (Comité, Admin y healthcheck)."""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("comite/", views.ComiteAuditoriaView.as_view(), name="auditoria"),
    path("admin-edificio/", views.AdminConfiguracionView.as_view(), name="configuracion"),
    path("healthcheck/", views.HealthCheckView.as_view(), name="healthcheck"),
]
