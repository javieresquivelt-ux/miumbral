"""Modelos de cuentas y membresías multi-comunidad de MiUmbral."""

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Usuario del sistema (campos estándar de Django)."""

    class Meta(AbstractUser.Meta):
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"


class MembresiaCondominio(models.Model):
    """Vínculo entre un usuario y un condominio con un rol específico (RBAC)."""

    class Rol(models.TextChoices):
        ADMIN = "ADMIN", "Administrador del Edificio"
        CONSERJE = "CONSERJE", "Conserje"
        COMITE = "COMITE", "Comité de Administración"
        RESIDENTE = "RESIDENTE", "Residente / Copropietario"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membresias",
    )
    condominio = models.ForeignKey(
        "core.Condominio",
        on_delete=models.CASCADE,
        related_name="membresias",
    )
    rol = models.CharField(max_length=20, choices=Rol.choices)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Membresía de condominio"
        verbose_name_plural = "Membresías de condominio"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "condominio"],
                name="uniq_membresia_usuario_condominio",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.condominio} ({self.get_rol_display()})"
