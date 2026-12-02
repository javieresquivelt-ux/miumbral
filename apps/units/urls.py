"""URLs del mantenedor de unidades (rol ADMIN)."""

from django.urls import path

from . import views

app_name = "unidades"

urlpatterns = [
    path("", views.TorreListView.as_view(), name="list"),
    path("torres/nueva/", views.TorreCreateView.as_view(), name="torre_create"),
    path("torres/<int:pk>/editar/", views.TorreUpdateView.as_view(), name="torre_update"),
    path("torres/<int:pk>/eliminar/", views.TorreDeleteView.as_view(), name="torre_delete"),
    path("unidades/nueva/", views.UnidadCreateView.as_view(), name="unidad_create"),
    path("unidades/<int:pk>/editar/", views.UnidadUpdateView.as_view(), name="unidad_update"),
    path("unidades/<int:pk>/eliminar/", views.UnidadDeleteView.as_view(), name="unidad_delete"),
    path("residentes/nuevo/", views.ResidenteCreateView.as_view(), name="residente_create"),
    path("residentes/<int:pk>/editar/", views.ResidenteUpdateView.as_view(), name="residente_update"),
    path("residentes/<int:pk>/eliminar/", views.ResidenteDeleteView.as_view(), name="residente_delete"),
]
