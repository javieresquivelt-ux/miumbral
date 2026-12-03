"""Modelos del libro de visitas digital y pre-autorizaciones."""

from django.conf import settings
from django.db import models


class Visita(models.Model):
    class TipoDocumento(models.TextChoices):
        RUT = "RUT", "RUT"
        PASAPORTE = "PASAPORTE", "Pasaporte"
        QR_CI_CHILE = "QR_CI_CHILE", "QR Cédula Chilena"

    class TipoVisita(models.TextChoices):
        RESIDENTE = "RESIDENTE", "Residente"
        SALA_EVENTOS = "SALA_EVENTOS", "Sala de Eventos"
        TECNICA = "TECNICA", "Técnica"

    class EstadoAutorizacion(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        AUTORIZADO_LLAMADA = "AUTORIZADO_LLAMADA", "Autorizado por llamada"
        PRE_AUTORIZADO = "PRE_AUTORIZADO", "Pre-autorizado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    unidad = models.ForeignKey(
        "units.Unidad", on_delete=models.CASCADE, related_name="visitas"
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="visitas_registradas",
    )
    tipo_documento = models.CharField(
        max_length=20, choices=TipoDocumento.choices, default=TipoDocumento.RUT
    )
    rut_documento = models.CharField(max_length=20)
    nombre_visitante = models.CharField(max_length=150)
    tipo_visita = models.CharField(
        max_length=20, choices=TipoVisita.choices, default=TipoVisita.RESIDENTE
    )
    empresa_proveedora = models.CharField(max_length=120, blank=True)
    especialidad = models.CharField(max_length=100, blank=True)
    es_programada = models.BooleanField(default=False)
    estado_autorizacion = models.CharField(
        max_length=20,
        choices=EstadoAutorizacion.choices,
        default=EstadoAutorizacion.PENDIENTE,
    )
    autorizado_por_nombre = models.CharField(max_length=150, blank=True)
    fecha_ingreso = models.DateTimeField(auto_now_add=True)
    fecha_salida = models.DateTimeField(null=True, blank=True)
    anonimizado = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Visita"
        verbose_name_plural = "Visitas"
        indexes = [
            models.Index(fields=["fecha_salida"]),
            models.Index(fields=["unidad", "fecha_ingreso"]),
            models.Index(fields=["rut_documento", "fecha_ingreso"]),
        ]

    def __str__(self):
        return self.nombre_visitante


class PreAutorizacion(models.Model):
    unidad = models.ForeignKey(
        "units.Unidad", on_delete=models.CASCADE, related_name="pre_autorizaciones"
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pre_autorizaciones",
    )
    rut_visitante = models.CharField(max_length=20)
    nombre_visitante = models.CharField(max_length=150)
    fecha_programada = models.DateField()
    utilizada = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pre-autorización"
        verbose_name_plural = "Pre-autorizaciones"

    def __str__(self):
        return f"{self.nombre_visitante} ({self.fecha_programada})"
