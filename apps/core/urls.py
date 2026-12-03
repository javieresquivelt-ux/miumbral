"""URLs del núcleo (Admin, gestión de usuarios, actividad y healthcheck)."""

from django.urls import path

from apps.accounts import views as accounts_views

from . import views

app_name = "core"

urlpatterns = [
    path("admin-edificio/", views.AdminConfiguracionView.as_view(), name="configuracion"),
    path("admin-edificio/actividad/", views.AdminActividadVisitasView.as_view(), name="actividad_visitas"),
    path(
        "admin-edificio/actividad/exportar-csv/",
        views.AdminActividadExportCSVView.as_view(),
        name="actividad_export_csv",
    ),
    path("admin-edificio/usuarios/", accounts_views.UsuariosListView.as_view(), name="usuarios"),
    path("admin-edificio/usuarios/nuevo/", accounts_views.UsuarioCreateView.as_view(), name="usuario_create"),
    path("admin-edificio/usuarios/<int:pk>/editar/", accounts_views.UsuarioUpdateView.as_view(), name="usuario_edit"),
    path(
        "admin-edificio/usuarios/residente/<int:pk>/acceso/",
        accounts_views.ResidenteHabilitarAccesoView.as_view(),
        name="residente_acceso",
    ),
    # Mantenedor de plataforma (solo superusuario)
    path("plataforma/condominios/", views.CondominiosPlataformaListView.as_view(), name="condominios_list"),
    path("plataforma/condominios/nuevo/", views.CondominioPlataformaCreateView.as_view(), name="condominio_create"),
    path("plataforma/condominios/<int:pk>/editar/", views.CondominioPlataformaUpdateView.as_view(), name="condominio_update"),
    path("plataforma/condominios/<int:pk>/estado/", views.CondominioPlataformaToggleEstadoView.as_view(), name="condominio_toggle_estado"),
    path("healthcheck/", views.HealthCheckView.as_view(), name="healthcheck"),
]
