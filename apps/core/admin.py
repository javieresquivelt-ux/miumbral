"""Registro de modelos del núcleo en el admin de Django."""

from django.contrib import admin

from .models import AuditLog, Condominio


@admin.register(Condominio)
class CondominioAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "direccion",
        "capacidad_estacionamientos_total",
        "meses_retencion_datos",
        "activo",
    )
    list_filter = ("activo",)
    search_fields = ("nombre", "direccion")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("condominio", "accion", "usuario", "timestamp")
    list_filter = ("condominio", "accion")
    search_fields = ("accion", "detalle")
    date_hierarchy = "timestamp"
    readonly_fields = ("condominio", "usuario", "accion", "detalle", "timestamp")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
