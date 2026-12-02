"""Vistas del mantenedor de unidades (CRUD admin)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView
from django.views.generic.edit import CreateView, DeleteView, UpdateView

from apps.core.mixins import RoleRequiredMixin, TenantQuerySetMixin

from .forms import ResidenteForm, TorreForm, UnidadForm
from .models import Residente, Torre, Unidad


class AdminCondominioMixin(LoginRequiredMixin, TenantQuerySetMixin, RoleRequiredMixin):
    roles_permitidos = ["ADMIN"]


# --- CRUD de Torre -----------------------------------------------------------

class TorreListView(AdminCondominioMixin, ListView):
    model = Torre
    template_name = "units/unidades_list.html"
    context_object_name = "torres"


class TorreCreateView(AdminCondominioMixin, CreateView):
    model = Torre
    form_class = TorreForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")

    def form_valid(self, form):
        form.instance.condominio = self.request.condominio_activo
        return super().form_valid(form)


class TorreUpdateView(AdminCondominioMixin, UpdateView):
    model = Torre
    form_class = TorreForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")


class TorreDeleteView(AdminCondominioMixin, DeleteView):
    model = Torre
    template_name = "units/object_confirm_delete.html"
    success_url = reverse_lazy("unidades:list")


# --- CRUD de Unidad ----------------------------------------------------------

class UnidadCreateView(AdminCondominioMixin, CreateView):
    model = Unidad
    form_class = UnidadForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs


class UnidadUpdateView(AdminCondominioMixin, UpdateView):
    model = Unidad
    form_class = UnidadForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")
    tenant_lookup = "torre__condominio"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs


class UnidadDeleteView(AdminCondominioMixin, DeleteView):
    model = Unidad
    template_name = "units/object_confirm_delete.html"
    success_url = reverse_lazy("unidades:list")
    tenant_lookup = "torre__condominio"


# --- CRUD de Residente -------------------------------------------------------

class ResidenteCreateView(AdminCondominioMixin, CreateView):
    model = Residente
    form_class = ResidenteForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs


class ResidenteUpdateView(AdminCondominioMixin, UpdateView):
    model = Residente
    form_class = ResidenteForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")
    tenant_lookup = "unidad__torre__condominio"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs


class ResidenteDeleteView(AdminCondominioMixin, DeleteView):
    model = Residente
    template_name = "units/object_confirm_delete.html"
    success_url = reverse_lazy("unidades:list")
    tenant_lookup = "unidad__torre__condominio"
