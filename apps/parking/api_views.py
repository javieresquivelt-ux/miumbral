"""Endpoints DRF de estacionamientos (/api/v1/parking/).

Los bloqueos estructurales (``Estacionamiento.bloqueado``, mantenedor ADMIN) y
los temporales (``BloqueoEstacionamiento``, conserjería) son aditivos por diseño
y se reflejan juntos en ``capacidad_operativa`` / ``cupos_libres``.
"""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsConserje, IsOperativoRead
from apps.core.services import registrar_audit_log

from .models import BloqueoEstacionamiento
from .serializers import BloqueoEstacionamientoSerializer
from .services import capacidad_operativa, capacidad_total, cupos_libres, estacionamientos_ocupados


class ParkingStatusView(APIView):
    permission_classes = [IsOperativoRead]

    def get(self, request):
        condominio = request.condominio_activo
        total = capacidad_total(condominio)
        operativa = capacidad_operativa(condominio)
        data = {
            "condominio_id": condominio.id,
            "condominio_nombre": condominio.nombre,
            "capacidad_total": total,
            "bloqueados_mantencion": total - operativa,
            "capacidad_operativa": operativa,
            "ocupados_actuales": estacionamientos_ocupados(condominio),
            "cupos_libres": cupos_libres(condominio),
        }
        return Response(data)


class BloqueoListView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsOperativoRead()]
        return [IsConserje()]

    def get(self, request):
        queryset = BloqueoEstacionamiento.objects.filter(
            condominio=request.condominio_activo
        ).order_by("-created_at")
        return Response(BloqueoEstacionamientoSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = BloqueoEstacionamientoSerializer(data=request.data)
        if serializer.is_valid():
            bloqueo = serializer.save(
                condominio=request.condominio_activo, creado_por=request.user
            )
            registrar_audit_log(
                request.condominio_activo,
                request.user,
                "BLOQUEO_CREADO",
                f"Bloqueo {bloqueo.pk} ({bloqueo.cantidad_bloqueada} cupos)",
            )
            return Response(
                BloqueoEstacionamientoSerializer(bloqueo).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BloqueoDetailView(APIView):
    permission_classes = [IsConserje]

    def patch(self, request, pk):
        bloqueo = get_object_or_404(
            BloqueoEstacionamiento, pk=pk, condominio=request.condominio_activo
        )
        serializer = BloqueoEstacionamientoSerializer(bloqueo, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            registrar_audit_log(
                request.condominio_activo,
                request.user,
                "BLOQUEO_ACTUALIZADO",
                f"Bloqueo {bloqueo.pk}",
            )
            return Response(BloqueoEstacionamientoSerializer(bloqueo).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
