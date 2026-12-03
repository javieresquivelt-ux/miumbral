"""Vistas del mantenedor de estacionamientos (CRUD admin)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView
from django.views.generic.edit import CreateView, DeleteView, UpdateView

from apps.core.mixins import RoleRequiredMixin, TenantQuerySetMixin
from apps.core.services import registrar_audit_log

from .forms import EstacionamientoForm
from .models import Estacionamiento


class AdminEstacionamientoMixin(LoginRequiredMixin, TenantQuerySetMixin, RoleRequiredMixin):
    tenant_lookup = "condominio"
    roles_permitidos = ["ADMIN"]


class EstacionamientoListView(AdminEstacionamientoMixin, ListView):
    model = Estacionamiento
    template_name = "admin_edificio/estacionamientos_list.html"
    context_object_name = "estacionamientos"


class EstacionamientoCreateView(AdminEstacionamientoMixin, CreateView):
    model = Estacionamiento
    form_class = EstacionamientoForm
    template_name = "admin_edificio/estacionamiento_form.html"
    success_url = reverse_lazy("parking:estacionamientos_list")

    def form_valid(self, form):
        form.instance.condominio = self.request.condominio_activo
        response = super().form_valid(form)
        registrar_audit_log(
            self.request.condominio_activo,
            self.request.user,
            "ESTACIONAMIENTO_CREADO",
            f"Espacio {self.object.numero} bloqueado={self.object.bloqueado}",
        )
        return response


class EstacionamientoUpdateView(AdminEstacionamientoMixin, UpdateView):
    model = Estacionamiento
    form_class = EstacionamientoForm
    template_name = "admin_edificio/estacionamiento_form.html"
    success_url = reverse_lazy("parking:estacionamientos_list")

    def get_object(self, queryset=None):
        return get_object_or_404(
            Estacionamiento,
            pk=self.kwargs["pk"],
            condominio=self.request.condominio_activo,
        )

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_audit_log(
            self.request.condominio_activo,
            self.request.user,
            "ESTACIONAMIENTO_ACTUALIZADO",
            f"Espacio {self.object.numero} bloqueado={self.object.bloqueado} motivo={self.object.motivo or '-'}",
        )
        return response


class EstacionamientoDeleteView(AdminEstacionamientoMixin, DeleteView):
    model = Estacionamiento
    template_name = "admin_edificio/estacionamiento_confirm_delete.html"
    success_url = reverse_lazy("parking:estacionamientos_list")

    def get_object(self, queryset=None):
        return get_object_or_404(
            Estacionamiento,
            pk=self.kwargs["pk"],
            condominio=self.request.condominio_activo,
        )

    def form_valid(self, form):
        numero = self.object.numero
        response = super().form_valid(form)
        registrar_audit_log(
            self.request.condominio_activo,
            self.request.user,
            "ESTACIONAMIENTO_ELIMINADO",
            f"Espacio {numero} eliminado",
        )
        return response
