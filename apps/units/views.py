"""Vistas del mantenedor de unidades (CRUD admin)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import ListView
from django.views.generic.edit import CreateView, DeleteView, UpdateView

from apps.accounts.models import MembresiaCondominio
from apps.core.mixins import RoleRequiredMixin, TenantQuerySetMixin
from apps.core.services import registrar_audit_log

from .forms import ResidenteForm, TorreForm, UnidadForm
from .models import Residente, Torre, Unidad

User = get_user_model()


class AdminCondominioMixin(LoginRequiredMixin, TenantQuerySetMixin, RoleRequiredMixin):
    roles_permitidos = ["ADMIN"]


class ResidenteFormValidMixin:
    """Crea la cuenta de acceso al Portal (rol RESIDENTE) al guardar el residente."""

    def form_valid(self, form):
        if form.cleaned_data.get("crear_acceso_portal"):
            self._crear_acceso_portal(form)
        return super().form_valid(form)

    def _crear_acceso_portal(self, form):
        with transaction.atomic():
            nombre = (form.cleaned_data.get("nombre_completo") or "").strip()
            partes = nombre.split(None, 1)
            nuevo_usuario = User.objects.create_user(
                username=form.cleaned_data["nuevo_username"].strip(),
                email=(form.cleaned_data.get("nuevo_email") or "").strip(),
                password=form.cleaned_data["nueva_password"],
                first_name=partes[0] if partes else "",
                last_name=partes[1] if len(partes) > 1 else "",
            )
            MembresiaCondominio.objects.create(
                user=nuevo_usuario,
                condominio=self.request.condominio_activo,
                rol=MembresiaCondominio.Rol.RESIDENTE,
                activo=True,
            )
            form.instance.user = nuevo_usuario
            registrar_audit_log(
                self.request.condominio_activo,
                self.request.user,
                "USUARIO_MEMBRESIA_CREADA",
                f"Usuario {nuevo_usuario.username} rol RESIDENTE (Portal Residente)",
            )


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

class ResidenteCreateView(AdminCondominioMixin, ResidenteFormValidMixin, CreateView):
    model = Residente
    form_class = ResidenteForm
    template_name = "units/object_form.html"
    success_url = reverse_lazy("unidades:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs


class ResidenteUpdateView(AdminCondominioMixin, ResidenteFormValidMixin, UpdateView):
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

    def form_valid(self, form):
        user = self.object.user
        condominio = self.request.condominio_activo
        response = super().form_valid(form)

        if user is not None:
            quedan_otros = Residente.objects.filter(
                user=user, unidad__torre__condominio=condominio, activo=True
            ).exists()
            if not quedan_otros:
                actualizados = MembresiaCondominio.objects.filter(
                    user=user,
                    condominio=condominio,
                    rol=MembresiaCondominio.Rol.RESIDENTE,
                    activo=True,
                ).update(activo=False)
                if actualizados:
                    registrar_audit_log(
                        condominio,
                        self.request.user,
                        "MEMBRESIA_DESACTIVADA",
                        f"Usuario {user.username} sin departamentos activos en el condominio",
                    )
        return response
