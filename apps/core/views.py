"""Vistas del núcleo: healthcheck, panel Comité (solo lectura), Admin y actividad."""

from datetime import datetime
from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from apps.core.mixins import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import registrar_audit_log
from apps.units.models import Residente
from apps.visits.models import Visita
from apps.visits.services import visita_excedida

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


class AdminActividadVisitasView(LoginRequiredMixin, RoleRequiredMixin, View):
    """Trazabilidad completa de visitas, estacionamientos y eventos.

    Accesible por ADMIN y COMITE en modo estrictamente de solo lectura
    (la vista solo implementa ``get``).
    """

    roles_permitidos = ["ADMIN", "COMITE"]
    template_name = "admin_edificio/actividad_visitas.html"
    page_size = 25

    def _parse_fecha(self, value):
        if not value:
            return None
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None

    def _querystring(self, params, exclude=()):
        data = {k: v for k, v in params.items() if v and k not in exclude}
        return urlencode(data)

    def get(self, request):
        condominio = request.condominio_activo
        q = (request.GET.get("q") or "").strip()
        estacionamiento = (request.GET.get("estacionamiento") or "todos").strip()
        tipo_visita = (request.GET.get("tipo_visita") or "").strip()
        accion_log = (request.GET.get("accion_log") or "").strip()
        desde = self._parse_fecha(request.GET.get("desde"))
        hasta = self._parse_fecha(request.GET.get("hasta"))

        visitas = (
            Visita.objects.filter(unidad__torre__condominio=condominio)
            .select_related("unidad__torre", "estacionamiento", "registrado_por")
            .prefetch_related(
                Prefetch(
                    "unidad__residentes",
                    queryset=Residente.objects.filter(activo=True),
                    to_attr="residentes_activos",
                )
            )
            .order_by("-fecha_ingreso")
        )

        if q:
            visitas = visitas.filter(
                Q(nombre_visitante__icontains=q)
                | Q(rut_documento__icontains=q)
                | Q(estacionamiento__patente__icontains=q)
                | Q(estacionamiento__numero_box__icontains=q)
                | Q(unidad__numero__icontains=q)
                | Q(unidad__torre__nombre__icontains=q)
            )
        if estacionamiento == "con":
            visitas = visitas.filter(estacionamiento__isnull=False)
        elif estacionamiento == "sin":
            visitas = visitas.filter(estacionamiento__isnull=True)
        elif estacionamiento == "excedidos":
            ahora = timezone.now()
            visitas = visitas.filter(
                Q(estacionamiento__tiempo_excedido=True)
                | Q(estacionamiento__hora_limite__lt=ahora, fecha_salida__isnull=True)
            )
        if tipo_visita in Visita.TipoVisita.values:
            visitas = visitas.filter(tipo_visita=tipo_visita)
        if desde:
            visitas = visitas.filter(fecha_ingreso__date__gte=desde)
        if hasta:
            visitas = visitas.filter(fecha_ingreso__date__lte=hasta)

        try:
            page_num = int(request.GET.get("page", 1))
        except ValueError:
            page_num = 1
        page = Paginator(visitas, self.page_size).get_page(page_num)

        ahora = timezone.now()
        filas = []
        for visita in page.object_list:
            est = getattr(visita, "estacionamiento", None)
            residentes = [r.nombre_completo for r in getattr(visita.unidad, "residentes_activos", [])]
            filas.append(
                {
                    "visita": visita,
                    "patente": est.patente if est else "",
                    "numero_box": est.numero_box if est else "",
                    "unidad_label": f"{visita.unidad.torre.nombre} - {visita.unidad.numero}",
                    "residentes": residentes,
                    "excedida": visita_excedida(visita, ahora),
                    "tiene_estacionamiento": est is not None,
                }
            )

        audit_qs = AuditLog.objects.filter(condominio=condominio)
        acciones = list(audit_qs.values_list("accion", flat=True).distinct())
        if accion_log:
            audit_qs = audit_qs.filter(accion=accion_log)
        try:
            log_page_num = int(request.GET.get("log_page", 1))
        except ValueError:
            log_page_num = 1
        audit_page = Paginator(audit_qs.order_by("-timestamp"), self.page_size).get_page(log_page_num)

        params = request.GET.copy()
        qs_visitas = self._querystring(params, exclude=("page", "log_page"))
        qs_log = self._querystring(params, exclude=("page", "log_page"))

        context = {
            "filas": filas,
            "visitas_page": page,
            "audit_logs": audit_page,
            "acciones": acciones,
            "filtros": {
                "q": q,
                "estacionamiento": estacionamiento,
                "tipo_visita": tipo_visita,
                "desde": request.GET.get("desde", ""),
                "hasta": request.GET.get("hasta", ""),
                "accion_log": accion_log,
            },
            "tipos_visita": Visita.TipoVisita.choices,
            "qs_visitas": qs_visitas,
            "qs_log": qs_log,
        }
        return render(request, self.template_name, context)
