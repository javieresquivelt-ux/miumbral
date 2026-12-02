"""Modelos de control de estacionamientos de visita (4 horas)."""

from django.conf import settings
from django.db import models


class EstacionamientoVisita(models.Model):
    visita = models.OneToOneField(
        "visits.Visita",
        on_delete=models.CASCADE,
        related_name="estacionamiento",
    )
    condominio = models.ForeignKey(
        "core.Condominio", on_delete=models.CASCADE, related_name="estacionamientos"
    )
    patente = models.CharField(max_length=12)
    numero_box = models.CharField(max_length=15, blank=True)
    hora_inicio = models.DateTimeField()
    hora_limite = models.DateTimeField()
    tiempo_excedido = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Estacionamiento de visita"
        verbose_name_plural = "Estacionamientos de visita"
        indexes = [
            models.Index(fields=["condominio", "hora_limite"]),
        ]

    def __str__(self):
        return f"{self.patente} ({self.visita.nombre_visitante})"


class BloqueoEstacionamiento(models.Model):
    condominio = models.ForeignKey(
        "core.Condominio", on_delete=models.CASCADE, related_name="bloqueos_estacionamiento"
    )
    cantidad_bloqueada = models.PositiveIntegerField()
    motivo = models.CharField(max_length=255)
    activo = models.BooleanField(default=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bloqueos_estacionamiento",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Bloqueo de estacionamiento"
        verbose_name_plural = "Bloqueos de estacionamiento"

    def __str__(self):
        return f"{self.condominio.nombre} - {self.cantidad_bloqueada} cupos ({self.motivo})"
