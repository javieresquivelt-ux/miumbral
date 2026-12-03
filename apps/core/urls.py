"""URLs del núcleo (Comité, Admin, gestión de usuarios y healthcheck)."""

from django.urls import path

from apps.accounts import views as accounts_views

from . import views

app_name = "core"

urlpatterns = [
    path("comite/", views.ComiteAuditoriaView.as_view(), name="auditoria"),
    path("admin-edificio/", views.AdminConfiguracionView.as_view(), name="configuracion"),
    path("admin-edificio/actividad/", views.AdminActividadVisitasView.as_view(), name="actividad_visitas"),
    path("admin-edificio/usuarios/", accounts_views.UsuariosListView.as_view(), name="usuarios"),
    path("admin-edificio/usuarios/nuevo/", accounts_views.UsuarioCreateView.as_view(), name="usuario_create"),
    path("admin-edificio/usuarios/<int:pk>/editar/", accounts_views.UsuarioUpdateView.as_view(), name="usuario_edit"),
    path(
        "admin-edificio/usuarios/residente/<int:pk>/acceso/",
        accounts_views.ResidenteHabilitarAccesoView.as_view(),
        name="residente_acceso",
    ),
    path("healthcheck/", views.HealthCheckView.as_view(), name="healthcheck"),
]
