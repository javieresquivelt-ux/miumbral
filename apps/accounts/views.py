"""Vistas de autenticación, selector de comunidad y gestión de membresías."""

from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse, reverse_lazy
from django.views import View
from django.views.generic import ListView
from django.views.generic.edit import UpdateView

from apps.core.mixins import RoleRequiredMixin
from apps.core.services import registrar_audit_log

from .forms import LoginForm, MembresiaRolForm, UsuarioMembresiaForm
from .models import MembresiaCondominio

User = get_user_model()

# Redirección según rol (las vistas destino se crean en hitos posteriores;
# si la URL aún no existe, se cae de forma segura a "/").
ROL_DASHBOARD_URLS = {
    MembresiaCondominio.Rol.ADMIN: "core:configuracion",
    MembresiaCondominio.Rol.CONSERJE: "conserjeria:consola",
    MembresiaCondominio.Rol.COMITE: "core:auditoria",
    MembresiaCondominio.Rol.RESIDENTE: "residente:portal",
}


def _membresias_activas(user):
    return MembresiaCondominio.objects.filter(user=user, activo=True).select_related("condominio")


def url_por_rol(rol: str) -> str:
    name = ROL_DASHBOARD_URLS.get(rol)
    if not name:
        return "/"
    try:
        return reverse(name)
    except NoReverseMatch:
        return "/"


def home_view(request):
    """Redirige según sesión: login, selector de comunidad o dashboard del rol."""
    if request.user.is_authenticated:
        membresia = getattr(request, "membresia_activa", None)
        if membresia is not None:
            return redirect(url_por_rol(membresia.rol))
        return redirect("accounts:select_condominio")
    return redirect("accounts:login")


def _asignar_condominio(request, membresia):
    request.session["condominio_id"] = membresia.condominio_id
    request.session["rol"] = membresia.rol


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            membresias = list(_membresias_activas(user))
            if len(membresias) == 1:
                _asignar_condominio(request, membresias[0])
                return redirect(url_por_rol(membresias[0].rol))
            if len(membresias) >= 2:
                return redirect("accounts:select_condominio")
            logout(request)
            form.add_error(None, "No tienes una membresía activa en ningún condominio.")
    else:
        form = LoginForm(request)
    return render(request, "accounts/login.html", {"form": form})


@login_required
def select_condominio(request):
    membresias = _membresias_activas(request.user)
    if not membresias.exists():
        return redirect("accounts:login")
    if membresias.count() == 1:
        membresia = membresias.first()
        _asignar_condominio(request, membresia)
        return redirect(url_por_rol(membresia.rol))
    if request.method == "POST":
        membresia = membresias.filter(condominio_id=request.POST.get("condominio_id")).first()
        if membresia:
            _asignar_condominio(request, membresia)
            return redirect(url_por_rol(membresia.rol))
    return render(request, "accounts/select_condominio.html", {"membresias": membresias})


# --- Gestión de usuarios y roles (solo ADMIN) --------------------------------

class AdminSoloMixin(LoginRequiredMixin, RoleRequiredMixin):
    roles_permitidos = ["ADMIN"]


class UsuariosListView(AdminSoloMixin, ListView):
    model = MembresiaCondominio
    template_name = "admin_edificio/usuarios_list.html"
    context_object_name = "membresias"

    def get_queryset(self):
        queryset = (
            MembresiaCondominio.objects.filter(condominio=self.request.condominio_activo)
            .select_related("user")
            .order_by("user__username")
        )

        q = (self.request.GET.get("q") or "").strip()
        rol = (self.request.GET.get("rol") or "").strip()
        estado = (self.request.GET.get("estado") or "").strip()

        if q:
            queryset = queryset.filter(
                Q(user__username__icontains=q)
                | Q(user__email__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
            )
        if rol in MembresiaCondominio.Rol.values:
            queryset = queryset.filter(rol=rol)
        if estado == "activo":
            queryset = queryset.filter(activo=True)
        elif estado == "inactivo":
            queryset = queryset.filter(activo=False)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = (self.request.GET.get("q") or "").strip()
        context["rol_actual"] = (self.request.GET.get("rol") or "").strip()
        context["estado_actual"] = (self.request.GET.get("estado") or "").strip()
        context["roles"] = MembresiaCondominio.Rol.choices
        return context


class UsuarioCreateView(AdminSoloMixin, View):
    template_name = "admin_edificio/usuario_form.html"

    def get(self, request):
        form = UsuarioMembresiaForm()
        return render(request, self.template_name, {"form": form, "creando": True})

    def post(self, request):
        form = UsuarioMembresiaForm(request.POST)
        if form.is_valid():
            condominio = request.condominio_activo
            username = form.cleaned_data["username"].strip()
            email = form.cleaned_data["email"].strip()

            user = User.objects.filter(username=username).first()
            if user is None and email:
                user = User.objects.filter(email=email).first()

            if user is not None:
                if MembresiaCondominio.objects.filter(user=user, condominio=condominio).exists():
                    form.add_error("username", "Este usuario ya tiene una membresía en este condominio.")
                    return render(request, self.template_name, {"form": form, "creando": True})
            else:
                if not form.cleaned_data["password"]:
                    form.add_error("password", "La contraseña es obligatoria para crear un usuario nuevo.")
                    return render(request, self.template_name, {"form": form, "creando": True})
                user = User.objects.create_user(
                    username=username,
                    password=form.cleaned_data["password"],
                    email=email,
                    first_name=form.cleaned_data["first_name"],
                    last_name=form.cleaned_data["last_name"],
                )

            membresia = MembresiaCondominio.objects.create(
                user=user,
                condominio=condominio,
                rol=form.cleaned_data["rol"],
                activo=True,
            )
            registrar_audit_log(
                condominio,
                request.user,
                "USUARIO_MEMBRESIA_CREADA",
                f"Usuario {user.username} rol {membresia.get_rol_display()}",
            )
            return redirect("core:usuarios")
        return render(request, self.template_name, {"form": form, "creando": True})


class UsuarioUpdateView(AdminSoloMixin, UpdateView):
    model = MembresiaCondominio
    form_class = MembresiaRolForm
    template_name = "admin_edificio/usuario_form.html"
    success_url = reverse_lazy("core:usuarios")

    def get_object(self, queryset=None):
        obj = get_object_or_404(
            MembresiaCondominio,
            pk=self.kwargs["pk"],
            condominio=self.request.condominio_activo,
        )
        self._rol_original = obj.rol
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["creando"] = False
        context["membresia"] = self.object
        return context

    def form_valid(self, form):
        es_propio = form.instance.user_id == self.request.user.id
        if es_propio and self._rol_original == MembresiaCondominio.Rol.ADMIN:
            quita_admin = form.cleaned_data.get("rol") != MembresiaCondominio.Rol.ADMIN
            se_desactiva = not form.cleaned_data.get("activo")
            if quita_admin or se_desactiva:
                form.add_error(None, "No puedes quitarte tu propio rol ADMIN ni desactivarte a ti mismo.")
                return self.form_invalid(form)

        self.object = form.save()
        registrar_audit_log(
            self.request.condominio_activo,
            self.request.user,
            "MEMBRESIA_ACTUALIZADA",
            f"Membresía {self.object.pk} usuario {self.object.user.username} "
            f"rol {self.object.get_rol_display()} activo {self.object.activo}",
        )
        return redirect(self.get_success_url())
