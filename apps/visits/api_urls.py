"""URLs de la API de visitas (/api/v1/visits/)."""

from django.urls import path

from . import api_views

app_name = "visits_api"

urlpatterns = [
    path("active/", api_views.VisitasActivasView.as_view(), name="active"),
    path("<int:pk>/checkout/", api_views.VisitaCheckoutView.as_view(), name="checkout"),
]
