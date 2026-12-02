"""Endpoints DRF de visitas (/api/v1/visits/)."""

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsConserje, IsOperativoRead
from apps.core.services import registrar_audit_log

from .models import Visita
from .serializers import VisitaActivaSerializer


class VisitasActivasView(APIView):
    permission_classes = [IsOperativoRead]

    def get(self, request):
        queryset = (
            Visita.objects.filter(
                unidad__torre__condominio=request.condominio_activo,
                fecha_salida__isnull=True,
            )
            .select_related("unidad__torre")
            .order_by("-fecha_ingreso")
        )
        return Response(VisitaActivaSerializer(queryset, many=True).data)


class VisitaCheckoutView(APIView):
    permission_classes = [IsConserje]

    def post(self, request, pk):
        visita = get_object_or_404(
            Visita, pk=pk, unidad__torre__condominio=request.condominio_activo
        )
        if visita.fecha_salida is not None:
            return Response(
                {"detail": "La visita ya registró salida."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ahora = timezone.now()
        visita.fecha_salida = ahora
        visita.save(update_fields=["fecha_salida"])

        estacionamiento = getattr(visita, "estacionamiento", None)
        if estacionamiento is not None:
            if ahora > estacionamiento.hora_limite:
                estacionamiento.tiempo_excedido = True
                estacionamiento.save(update_fields=["tiempo_excedido"])
            registrar_audit_log(
                request.condominio_activo,
                request.user,
                "ESTACIONAMIENTO_LIBERADO",
                f"Visita {visita.pk} / Patente {estacionamiento.patente}",
            )

        registrar_audit_log(
            request.condominio_activo,
            request.user,
            "CHECKOUT_VISITA",
            f"Visita {visita.pk}",
        )
        return Response(VisitaActivaSerializer(visita).data)
