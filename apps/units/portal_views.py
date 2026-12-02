"""Portal de residente (rol RESIDENTE)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views import View

from apps.core.mixins import RoleRequiredMixin
from apps.core.services import registrar_audit_log
from apps.visits.forms import PreAutorizacionForm
from apps.visits.models import PreAutorizacion, Visita

from .forms import ResidentePhoneForm
from .models import Residente, Unidad


class ResidentePortalView(LoginRequiredMixin, RoleRequiredMixin, View):
    roles_permitidos = ["RESIDENTE"]
    template_name = "units/residente_portal.html"

    def _unidades(self, request):
        return (
            Unidad.objects.filter(
                residentes__user=request.user,
                residentes__activo=True,
                torre__condominio=request.condominio_activo,
            )
            .distinct()
        )

    def get(self, request):
        unidades = self._unidades(request)
        context = {
            "unidades": unidades,
            "visitas": Visita.objects.filter(unidad__in=unidades).order_by("-fecha_ingreso")[:50],
            "pre_autorizaciones": PreAutorizacion.objects.filter(unidad__in=unidades).order_by("-created_at")[:50],
            "residentes": Residente.objects.filter(
                user=request.user, activo=True, unidad__in=unidades
            ),
            "pre_form": PreAutorizacionForm(),
        }
        return render(request, self.template_name, context)

    def post(self, request):
        unidades = self._unidades(request)

        if "crear_preautorizacion" in request.POST:
            form = PreAutorizacionForm(request.POST)
            if form.is_valid():
                pre = form.save(commit=False)
                pre.creado_por = request.user
                primera = unidades.first()
                if primera is not None:
                    pre.unidad = primera
                    pre.save()
                    registrar_audit_log(
                        request.condominio_activo,
                        request.user,
                        "PRE_AUTORIZACION_CREADA",
                        f"PreAutorizacion {pre.pk}",
                    )
        elif "editar_telefono" in request.POST:
            residente = Residente.objects.filter(
                pk=request.POST.get("residente_id"),
                user=request.user,
                unidad__in=unidades,
            ).first()
            if residente is not None:
                form = ResidentePhoneForm(request.POST, instance=residente)
                if form.is_valid():
                    form.save()
                    registrar_audit_log(
                        request.condominio_activo,
                        request.user,
                        "RESIDENTE_ACTUALIZADO",
                        f"Residente {residente.pk}",
                    )

        return redirect("residente:portal")
