"""Registro de modelos de cuentas en el admin de Django."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import MembresiaCondominio, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    pass


@admin.register(MembresiaCondominio)
class MembresiaCondominioAdmin(admin.ModelAdmin):
    list_display = ("user", "condominio", "rol", "activo")
    list_filter = ("rol", "activo", "condominio")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
    )
    autocomplete_fields = ("user", "condominio")
