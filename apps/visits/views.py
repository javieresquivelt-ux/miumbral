"""Vistas del libro de visitas digital (conserjería)."""

import json
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView
from django.views.generic.edit import CreateView

from apps.core.mixins import RoleRequiredMixin
from apps.core.services import registrar_audit_log
from apps.core.validators import extraer_rut_desde_input
from apps.parking.models import EstacionamientoVisita
from apps.parking.services import cupos_libres
from apps.units.models import Residente, Unidad

from .forms import VisitaForm
from .models import PreAutorizacion, Visita
from .services import patentes_recientes, preautorizacion_vigente, visitante_reciente


class ConserjeMixin(LoginRequiredMixin, RoleRequiredMixin):
    roles_permitidos = ["ADMIN", "CONSERJE"]


class ConsolaView(ConserjeMixin, TemplateView):
    template_name = "conserjeria/consola.html"


class VisitaFormView(ConserjeMixin, CreateView):
    model = Visita
    form_class = VisitaForm
    template_name = "conserjeria/visita_form.html"
    success_url = reverse_lazy("conserjeria:visita_form")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        tipo = self.request.GET.get("tipo")
        if tipo in Visita.TipoVisita.values:
            initial["tipo_visita"] = tipo
        return initial

    def form_valid(self, form):
        patente = (form.cleaned_data.get("patente") or "").strip()
        numero_box = (form.cleaned_data.get("numero_box") or "").strip()
        condominio = self.request.condominio_activo
        asignar_estacionamiento = bool(patente or numero_box)

        if asignar_estacionamiento and cupos_libres(condominio) <= 0:
            campo = "patente" if patente else "numero_box"
            form.add_error(campo, "No hay cupos de estacionamiento disponibles.")
            return self.form_invalid(form)

        visita = form.instance
        visita.registrado_por = self.request.user

        pre_autorizacion = self._detectar_preautorizacion(form.cleaned_data)
        if pre_autorizacion is not None:
            visita.estado_autorizacion = Visita.EstadoAutorizacion.PRE_AUTORIZADO
            visita.es_programada = True

        self.object = form.save()

        if asignar_estacionamiento:
            ahora = timezone.now()
            EstacionamientoVisita.objects.create(
                visita=self.object,
                condominio=condominio,
                patente=patente,
                numero_box=numero_box,
                hora_inicio=ahora,
                hora_limite=ahora + timedelta(hours=4),
            )
            registrar_audit_log(
                condominio,
                self.request.user,
                "ESTACIONAMIENTO_ASIGNADO",
                f"Visita {self.object.pk} / Patente {patente or '-'} / Box {numero_box or '-'}",
            )

        if pre_autorizacion is not None:
            pre_autorizacion.utilizada = True
            pre_autorizacion.save(update_fields=["utilizada"])
            registrar_audit_log(
                self.request.condominio_activo,
                self.request.user,
                "PRE_AUTORIZACION_CONSUMIDA",
                f"Visita {self.object.pk} / PreAutorizacion {pre_autorizacion.pk}",
            )

        registrar_audit_log(
            condominio,
            self.request.user,
            "VISITA_REGISTRADA",
            f"Visita {self.object.pk} ({self.object.get_tipo_visita_display()})",
        )

        detalle = f"Visita de {self.object.nombre_visitante} registrada"
        if asignar_estacionamiento:
            detalle += f" · Box {numero_box or '(sin número)'}" + (f" · Patente {patente}" if patente else "")
        messages.success(self.request, detalle + ".")
        return redirect(self.get_success_url())

    def _detectar_preautorizacion(self, data):
        return preautorizacion_vigente(data.get("unidad"), data.get("rut_documento"))


class ResidentesUnidadView(ConserjeMixin, View):
    """Devuelve residentes, teléfonos y pre-autorizaciones vigentes de una unidad."""

    def get(self, request, unidad_id):
        unidad = get_object_or_404(
            Unidad, pk=unidad_id, torre__condominio=request.condominio_activo
        )
        residentes = Residente.objects.filter(unidad=unidad, activo=True)
        pre_autorizaciones = PreAutorizacion.objects.filter(
            unidad=unidad,
            fecha_programada=timezone.localdate(),
            utilizada=False,
        ).order_by("created_at")
        data = {
            "unidad": {
                "id": unidad.id,
                "numero": unidad.numero,
                "torre": unidad.torre.nombre,
                "tipo": unidad.get_tipo_display(),
            },
            "residentes": [
                {
                    "nombre": r.nombre_completo,
                    "telefono_principal": r.telefono_principal,
                    "telefono_secundario": r.telefono_secundario,
                }
                for r in residentes
            ],
            "pre_autorizaciones": [
                {
                    "id": p.id,
                    "rut_visitante": p.rut_visitante,
                    "nombre_visitante": p.nombre_visitante,
                }
                for p in pre_autorizaciones
            ],
        }
        return JsonResponse(data)


class PreautorizacionLookupView(ConserjeMixin, View):
    """Verifica en vivo si existe una pre-autorización vigente para unidad + RUT hoy."""

    def get(self, request, unidad_id):
        unidad = get_object_or_404(
            Unidad, pk=unidad_id, torre__condominio=request.condominio_activo
        )
        rut = (request.GET.get("rut") or "").strip()
        pre_autorizacion = preautorizacion_vigente(unidad, rut)
        if pre_autorizacion is None:
            return JsonResponse({"encontrada": False})
        return JsonResponse(
            {
                "encontrada": True,
                "id": pre_autorizacion.id,
                "rut_visitante": pre_autorizacion.rut_visitante,
                "nombre_visitante": pre_autorizacion.nombre_visitante,
            }
        )


class VisitanteLookupView(ConserjeMixin, View):
    """Devuelve visitante frecuente y patentes sugeridas dentro de la retención."""

    def get(self, request):
        rut = extraer_rut_desde_input(request.GET.get("rut", ""))
        if not rut:
            return JsonResponse({"encontrado": False, "patentes": [], "patente_reciente": ""})

        patentes = patentes_recientes(request.condominio_activo, rut)
        data = {
            "encontrado": False,
            "patentes": patentes,
            "patente_reciente": patentes[0] if patentes else "",
        }

        visitante = visitante_reciente(request.condominio_activo, rut)
        if visitante is None:
            return JsonResponse(data)

        data.update(
            {
                "encontrado": True,
                "rut_formateado": rut,
                "nombre_visitante": visitante.nombre_visitante,
                "empresa_proveedora": visitante.empresa_proveedora,
                "especialidad": visitante.especialidad,
                "ultima_visita": visitante.fecha_ingreso.strftime("%d/%m/%Y"),
            }
        )
        return JsonResponse(data)


class DescartarPatenteView(ConserjeMixin, View):
    """Oculta una patente de las sugerencias sin borrar su registro histórico."""

    def post(self, request):
        if request.content_type == "application/json":
            try:
                datos = json.loads(request.body)
            except (ValueError, TypeError):
                return JsonResponse({"ok": False, "error": "JSON inválido."}, status=400)
        else:
            datos = request.POST

        rut = extraer_rut_desde_input(datos.get("rut", ""))
        patente = (datos.get("patente") or "").strip().upper()
        if not rut or not patente:
            return JsonResponse(
                {"ok": False, "error": "rut y patente son obligatorios."}, status=400
            )

        limite = timezone.now() - relativedelta(
            months=request.condominio_activo.meses_retencion_datos
        )
        actualizadas = EstacionamientoVisita.objects.filter(
            condominio=request.condominio_activo,
            visita__rut_documento=rut,
            visita__anonimizado=False,
            visita__fecha_ingreso__gte=limite,
            patente__iexact=patente,
            oculta_sugerencia=False,
        ).update(oculta_sugerencia=True)

        registrar_audit_log(
            request.condominio_activo,
            request.user,
            "PATENTE_SUGERENCIA_DESCARTADA",
            f"RUT {rut} / Patente {patente}",
        )
        return JsonResponse({"ok": True, "descartadas": actualizadas})
