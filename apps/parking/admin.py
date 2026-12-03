"""Registro de los modelos de estacionamiento en el admin de Django."""

from django.contrib import admin

from .models import BloqueoEstacionamiento, Estacionamiento, EstacionamientoVisita


@admin.register(Estacionamiento)
class EstacionamientoAdmin(admin.ModelAdmin):
    list_display = ("numero", "condominio", "ubicacion", "bloqueado", "motivo")
    list_filter = ("condominio", "bloqueado")
    search_fields = ("numero", "ubicacion")


@admin.register(EstacionamientoVisita)
class EstacionamientoVisitaAdmin(admin.ModelAdmin):
    list_display = ("patente", "visita", "condominio", "hora_limite", "tiempo_excedido")
    list_filter = ("condominio", "tiempo_excedido")
    search_fields = ("patente", "visita__nombre_visitante")


@admin.register(BloqueoEstacionamiento)
class BloqueoEstacionamientoAdmin(admin.ModelAdmin):
    list_display = ("condominio", "cantidad_bloqueada", "motivo", "activo")
    list_filter = ("condominio", "activo")
    search_fields = ("motivo",)
