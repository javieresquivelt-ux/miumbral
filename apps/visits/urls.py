"""URLs de conserjería (libro de visitas)."""

from django.urls import path

from . import views

app_name = "conserjeria"

urlpatterns = [
    path("visita/", views.VisitaFormView.as_view(), name="visita_form"),
    path(
        "api/unidad/<int:unidad_id>/residentes/",
        views.ResidentesUnidadView.as_view(),
        name="residentes_unidad",
    ),
]
