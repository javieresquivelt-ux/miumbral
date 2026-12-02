"""Vistas del núcleo: healthcheck, panel Comité (solo lectura) y Admin."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from apps.core.mixins import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import registrar_audit_log
from apps.visits.models import Visita

from .forms import CondominioConfigForm


class HealthCheckView(View):
    def get(self, request):
        return JsonResponse({"status": "ok"})


class AdminConfiguracionView(LoginRequiredMixin, RoleRequiredMixin, View):
    roles_permitidos = ["ADMIN"]
    template_name = "admin_edificio/configuracion.html"

    def get(self, request):
        form = CondominioConfigForm(instance=request.condominio_activo)
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = CondominioConfigForm(request.POST, instance=request.condominio_activo)
        if form.is_valid():
            form.save()
            registrar_audit_log(
                request.condominio_activo,
                request.user,
                "CONFIGURACION_ACTUALIZADA",
                "Parámetros del condominio actualizados",
            )
            return redirect("core:configuracion")
        return render(request, self.template_name, {"form": form})


class ComiteAuditoriaView(LoginRequiredMixin, RoleRequiredMixin, View):
    roles_permitidos = ["COMITE"]
    template_name = "comite/auditoria.html"

    def get(self, request):
        condominio = request.condominio_activo
        context = {
            "visitas_activas": Visita.objects.filter(
                unidad__torre__condominio=condominio, fecha_salida__isnull=True
            ).count(),
            "visitas_hoy": Visita.objects.filter(
                unidad__torre__condominio=condominio,
                fecha_ingreso__date=timezone.localdate(),
            ).count(),
            "audit_logs": AuditLog.objects.filter(condominio=condominio).order_by("-timestamp")[:50],
        }
        return render(request, self.template_name, context)
