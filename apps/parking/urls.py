"""URLs de estacionamientos: mantenedor ADMIN + API DRF (/api/v1/parking/)."""

from django.urls import path

from . import api_views, views

app_name = "parking"

urlpatterns = [
    # Mantenedor (solo ADMIN)
    path(
        "admin-edificio/estacionamientos/",
        views.EstacionamientoListView.as_view(),
        name="estacionamientos_list",
    ),
    path(
        "admin-edificio/estacionamientos/nuevo/",
        views.EstacionamientoCreateView.as_view(),
        name="estacionamiento_create",
    ),
    path(
        "admin-edificio/estacionamientos/<int:pk>/editar/",
        views.EstacionamientoUpdateView.as_view(),
        name="estacionamiento_update",
    ),
    path(
        "admin-edificio/estacionamientos/<int:pk>/eliminar/",
        views.EstacionamientoDeleteView.as_view(),
        name="estacionamiento_delete",
    ),
    # API DRF
    path("status/", api_views.ParkingStatusView.as_view(), name="status"),
    path("blocks/", api_views.BloqueoListView.as_view(), name="blocks"),
    path("blocks/<int:pk>/", api_views.BloqueoDetailView.as_view(), name="blocks_detail"),
]
