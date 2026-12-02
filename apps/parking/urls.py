"""URLs de la API de estacionamientos (/api/v1/parking/)."""

from django.urls import path

from . import api_views

app_name = "parking"

urlpatterns = [
    path("status/", api_views.ParkingStatusView.as_view(), name="status"),
    path("blocks/", api_views.BloqueoListView.as_view(), name="blocks"),
    path("blocks/<int:pk>/", api_views.BloqueoDetailView.as_view(), name="blocks_detail"),
]
