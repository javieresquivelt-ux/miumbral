"""Modelos de unidades, torres y residentes (mantenedores multi-tenant)."""

from django.conf import settings
from django.db import models


class Torre(models.Model):
    condominio = models.ForeignKey(
        "core.Condominio", on_delete=models.CASCADE, related_name="torres"
    )
    nombre = models.CharField(max_length=50)

    class Meta:
        verbose_name = "Torre"
        verbose_name_plural = "Torres"
        constraints = [
            models.UniqueConstraint(
                fields=["condominio", "nombre"], name="uniq_torre_condominio_nombre"
            ),
        ]

    def __str__(self):
        return f"{self.condominio.nombre} - {self.nombre}"


class Unidad(models.Model):
    class Tipo(models.TextChoices):
        DEPTO = "DEPTO", "Departamento"
        CASA = "CASA", "Casa"
        SALA_EVENTOS = "SALA_EVENTOS", "Sala de Eventos"

    torre = models.ForeignKey(Torre, on_delete=models.CASCADE, related_name="unidades")
    numero = models.CharField(max_length=20)
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.DEPTO)

    class Meta:
        verbose_name = "Unidad"
        verbose_name_plural = "Unidades"
        constraints = [
            models.UniqueConstraint(
                fields=["torre", "numero"], name="uniq_unidad_torre_numero"
            ),
        ]

    @property
    def condominio(self):
        return self.torre.condominio

    def __str__(self):
        return f"{self.torre.nombre} - {self.numero}"


class Residente(models.Model):
    unidad = models.ForeignKey(Unidad, on_delete=models.CASCADE, related_name="residentes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="residentes",
    )
    nombre_completo = models.CharField(max_length=150)
    telefono_principal = models.CharField(max_length=20)
    telefono_secundario = models.CharField(max_length=20, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Residente"
        verbose_name_plural = "Residentes"

    def __str__(self):
        return self.nombre_completo
