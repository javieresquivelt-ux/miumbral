"""URLs del portal de residente (rol RESIDENTE)."""

from django.urls import path

from . import portal_views

app_name = "residente"

urlpatterns = [
    path("", portal_views.ResidentePortalView.as_view(), name="portal"),
]
