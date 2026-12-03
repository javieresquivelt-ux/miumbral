"""Vistas del núcleo: healthcheck, configuración Admin, actividad y exportación CSV."""

import csv
from datetime import datetime
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.text import slugify
from django.views import View
from django.views.generic import ListView
from django.views.generic.edit import CreateView, UpdateView

from apps.accounts.models import MembresiaCondominio
from apps.core.mixins import RoleRequiredMixin, SuperuserRequiredMixin
from apps.core.models import AuditLog, Condominio
from apps.core.services import registrar_audit_log
from apps.units.models import Residente
from apps.visits.models import Visita
from apps.visits.services import visita_excedida

from .forms import CondominioConfigForm, CondominioPlataformaForm


def _parse_fecha(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _querystring(params, exclude=()):
    data = {k: v for k, v in params.items() if v and k not in exclude}
    return urlencode(data)


def _filtrar_visitas_actividad(request):
    """Devuelve ``(queryset, filtros)`` compartido por la vista web y el CSV.

    Centraliza el aislamiento por condominio, los `select_related`/`Prefetch`
    y todos los filtros GET, de modo que ambas salidas usen exactamente el
    mismo conjunto de visitas.
    """
    condominio = request.condominio_activo
    q = (request.GET.get("q") or "").strip()
    estacionamiento = (request.GET.get("estacionamiento") or "todos").strip()
    tipo_visita = (request.GET.get("tipo_visita") or "").strip()
    accion_log = (request.GET.get("accion_log") or "").strip()
    desde = _parse_fecha(request.GET.get("desde"))
    hasta = _parse_fecha(request.GET.get("hasta"))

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

    filtros = {
        "q": q,
        "estacionamiento": estacionamiento,
        "tipo_visita": tipo_visita,
        "desde": request.GET.get("desde", ""),
        "hasta": request.GET.get("hasta", ""),
        "accion_log": accion_log,
    }
    return visitas, filtros


def _csv_safe(valor):
    """Previene CSV Injection: prefija `'` a celdas que empiezan con fórmula."""
    texto = "" if valor is None else str(valor)
    if texto.strip().startswith(("=", "+", "-", "@")):
        return "'" + texto
    return texto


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


class AdminActividadVisitasView(LoginRequiredMixin, RoleRequiredMixin, View):
    """Trazabilidad completa de visitas, estacionamientos y eventos.

    Accesible por ADMIN y COMITE en modo estrictamente de solo lectura
    (la vista solo implementa ``get``).
    """

    roles_permitidos = ["ADMIN", "COMITE"]
    template_name = "admin_edificio/actividad_visitas.html"
    page_size = 25

    def get(self, request):
        condominio = request.condominio_activo
        visitas, filtros = _filtrar_visitas_actividad(request)
        accion_log = filtros["accion_log"]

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
        qs_visitas = _querystring(params, exclude=("page", "log_page"))
        qs_log = qs_visitas

        context = {
            "filas": filas,
            "visitas_page": page,
            "visitas_activas": Visita.objects.filter(
                unidad__torre__condominio=condominio, fecha_salida__isnull=True
            ).count(),
            "visitas_hoy": Visita.objects.filter(
                unidad__torre__condominio=condominio,
                fecha_ingreso__date=timezone.localdate(),
            ).count(),
            "audit_logs": audit_page,
            "acciones": acciones,
            "filtros": filtros,
            "tipos_visita": Visita.TipoVisita.choices,
            "qs_visitas": qs_visitas,
            "qs_log": qs_log,
            "querystring_filtros": qs_visitas,
        }
        return render(request, self.template_name, context)


class AdminActividadExportCSVView(LoginRequiredMixin, RoleRequiredMixin, View):
    """Exporta a CSV las visitas filtradas (sin paginación ni bitácora)."""

    roles_permitidos = ["ADMIN", "COMITE"]

    def get(self, request):
        condominio = request.condominio_activo
        visitas, _filtros = _filtrar_visitas_actividad(request)
        ahora = timezone.now()

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response.write("\ufeff")
        nombre_archivo = "actividad_visitas_{}_{}.csv".format(
            slugify(condominio.nombre), timezone.localdate().strftime("%Y%m%d")
        )
        response["Content-Disposition"] = f'attachment; filename="{nombre_archivo}"'

        writer = csv.writer(response)
        writer.writerow(
            [
                "ID",
                "Fecha Ingreso",
                "Visitante",
                "RUT / Documento",
                "Tipo Visita",
                "Unidad",
                "Residente(s)",
                "Estado Autorización",
                "Autorizado Por",
                "Box Estacionamiento",
                "Patente",
                "Hora Salida",
                "Tiempo Excedido",
                "Anonimizado",
            ]
        )

        total = 0
        for visita in visitas:
            estacionamiento = getattr(visita, "estacionamiento", None)
            residentes = [
                r.nombre_completo
                for r in getattr(visita.unidad, "residentes_activos", [])
            ]
            salida = (
                timezone.localtime(visita.fecha_salida).strftime("%d/%m/%Y %H:%M")
                if visita.fecha_salida
                else "En recinto"
            )
            writer.writerow(
                [
                    visita.pk,
                    _csv_safe(
                        timezone.localtime(visita.fecha_ingreso).strftime("%d/%m/%Y %H:%M")
                    ),
                    _csv_safe(visita.nombre_visitante),
                    _csv_safe(visita.rut_documento),
                    _csv_safe(visita.get_tipo_visita_display()),
                    _csv_safe(f"{visita.unidad.torre.nombre} - {visita.unidad.numero}"),
                    _csv_safe(", ".join(residentes)),
                    _csv_safe(visita.get_estado_autorizacion_display()),
                    _csv_safe(visita.autorizado_por_nombre),
                    _csv_safe(estacionamiento.numero_box if estacionamiento else ""),
                    _csv_safe(estacionamiento.patente if estacionamiento else ""),
                    _csv_safe(salida),
                    "Sí" if visita_excedida(visita, ahora) else "No",
                    "Sí" if visita.anonimizado else "No",
                ]
            )
            total += 1

        registrar_audit_log(
            condominio,
            request.user,
            "EXPORTACION_CSV_ACTIVIDAD",
            f"{total} registros exportados",
        )
        return response


class CondominiosPlataformaListView(SuperuserRequiredMixin, ListView):
    """Mantenedor de condominios de toda la plataforma (solo superusuario)."""

    model = Condominio
    template_name = "plataforma/condominios_list.html"
    context_object_name = "condominios"
    paginate_by = 20

    def get_queryset(self):
        queryset = Condominio.objects.all().order_by("nombre")
        q = (self.request.GET.get("q") or "").strip()
        estado = (self.request.GET.get("estado") or "").strip()
        if q:
            queryset = queryset.filter(Q(nombre__icontains=q) | Q(direccion__icontains=q))
        if estado == "activo":
            queryset = queryset.filter(activo=True)
        elif estado == "inactivo":
            queryset = queryset.filter(activo=False)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = (self.request.GET.get("q") or "").strip()
        context["estado_actual"] = (self.request.GET.get("estado") or "").strip()
        return context


class CondominioPlataformaCreateView(SuperuserRequiredMixin, CreateView):
    model = Condominio
    form_class = CondominioPlataformaForm
    template_name = "plataforma/condominio_form.html"
    success_url = reverse_lazy("core:condominios_list")

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            MembresiaCondominio.objects.create(
                user=self.request.user,
                condominio=self.object,
                rol=MembresiaCondominio.Rol.ADMIN,
                activo=True,
            )
            registrar_audit_log(
                self.object,
                self.request.user,
                "CONDOMINIO_CREADO",
                f"Condominio {self.object.nombre} creado desde plataforma",
            )
        messages.success(self.request, f"Condominio {self.object.nombre} creado.")
        return response


class CondominioPlataformaUpdateView(SuperuserRequiredMixin, UpdateView):
    model = Condominio
    form_class = CondominioPlataformaForm
    template_name = "plataforma/condominio_form.html"
    success_url = reverse_lazy("core:condominios_list")

    def get_object(self, queryset=None):
        return get_object_or_404(Condominio, pk=self.kwargs["pk"])

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_audit_log(
            self.object,
            self.request.user,
            "CONDOMINIO_ACTUALIZADO",
            f"Condominio {self.object.nombre} actualizado",
        )
        messages.success(self.request, f"Condominio {self.object.nombre} actualizado.")
        return response


class CondominioPlataformaToggleEstadoView(SuperuserRequiredMixin, View):
    """Da de baja (activo=False) o reactiva un condominio, sin DELETE."""

    def post(self, request, pk):
        condominio = get_object_or_404(Condominio, pk=pk)
        condominio.activo = not condominio.activo
        condominio.save(update_fields=["activo"])

        if not condominio.activo and request.session.get("condominio_id") == condominio.id:
            request.session.pop("condominio_id", None)
            request.session.pop("rol", None)

        registrar_audit_log(
            condominio,
            request.user,
            "CONDOMINIO_ESTADO_CAMBIADO",
            f"Condominio {condominio.nombre} activo={condominio.activo}",
        )
        estado = "activado" if condominio.activo else "dado de baja"
        messages.success(request, f"Condominio {condominio.nombre} {estado}.")
        return redirect("core:condominios_list")
