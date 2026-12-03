"""URLs de conserjería (libro de visitas)."""

from django.urls import path

from . import views

app_name = "conserjeria"

urlpatterns = [
    path("consola/", views.ConsolaView.as_view(), name="consola"),
    path("visita/", views.VisitaFormView.as_view(), name="visita_form"),
    path(
        "api/unidad/<int:unidad_id>/residentes/",
        views.ResidentesUnidadView.as_view(),
        name="residentes_unidad",
    ),
    path(
        "api/unidad/<int:unidad_id>/preautorizacion/",
        views.PreautorizacionLookupView.as_view(),
        name="preautorizacion_lookup",
    ),
    path(
        "api/visitante/",
        views.VisitanteLookupView.as_view(),
        name="visitante_lookup",
    ),
    path(
        "api/visitante/patente-descartar/",
        views.DescartarPatenteView.as_view(),
        name="visitante_descartar_patente",
    ),
]
