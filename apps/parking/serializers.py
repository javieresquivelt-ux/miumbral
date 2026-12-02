"""Serializers de la API de estacionamientos."""

from rest_framework import serializers

from .models import BloqueoEstacionamiento, EstacionamientoVisita


class BloqueoEstacionamientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = BloqueoEstacionamiento
        fields = ["id", "cantidad_bloqueada", "motivo", "activo", "created_at"]
        read_only_fields = ["id", "created_at"]


class EstacionamientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstacionamientoVisita
        fields = ["patente", "numero_box", "hora_inicio", "hora_limite", "tiempo_excedido"]
