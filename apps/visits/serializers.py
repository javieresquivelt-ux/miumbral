"""Serializers de la API de visitas."""

from rest_framework import serializers

from apps.parking.serializers import EstacionamientoSerializer

from .models import Visita


class VisitaActivaSerializer(serializers.ModelSerializer):
    unidad_label = serializers.SerializerMethodField()
    estacionamiento = serializers.SerializerMethodField()

    class Meta:
        model = Visita
        fields = [
            "id",
            "nombre_visitante",
            "rut_documento",
            "tipo_visita",
            "unidad_label",
            "estado_autorizacion",
            "fecha_ingreso",
            "estacionamiento",
        ]

    def get_unidad_label(self, obj):
        return f"{obj.unidad.torre.nombre} - {obj.unidad.numero}"

    def get_estacionamiento(self, obj):
        estacionamiento = getattr(obj, "estacionamiento", None)
        return (
            EstacionamientoSerializer(estacionamiento).data
            if estacionamiento is not None
            else None
        )
