"""Vistas de autenticación, selector de comunidad y gestión de membresías."""

from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse, reverse_lazy
from django.views import View
from django.views.generic import ListView
from django.views.generic.edit import UpdateView

from apps.core.mixins import RoleRequiredMixin
from apps.core.services import registrar_audit_log
from apps.units.models import Residente

from .forms import LoginForm, MembresiaRolForm, ResidenteAccesoForm, UsuarioMembresiaForm
from .models import MembresiaCondominio

User = get_user_model()

# Redirección según rol (las vistas destino se crean en hitos posteriores;
# si la URL aún no existe, se cae de forma segura a "/").
ROL_DASHBOARD_URLS = {
    MembresiaCondominio.Rol.ADMIN: "core:configuracion",
    MembresiaCondominio.Rol.CONSERJE: "conserjeria:consola",
    MembresiaCondominio.Rol.COMITE: "core:actividad_visitas",
    MembresiaCondominio.Rol.RESIDENTE: "residente:portal",
}


def _membresias_activas(user):
    return MembresiaCondominio.objects.filter(
        user=user, activo=True, condominio__activo=True
    ).select_related("condominio")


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
            if user.is_superuser:
                # El superusuario puede gestionar la plataforma sin condominios activos.
                request.session.pop("condominio_id", None)
                request.session.pop("rol", None)
                return redirect("accounts:select_condominio")
            logout(request)
            form.add_error(None, "No tienes una membresía activa en ningún condominio.")
    else:
        form = LoginForm(request)
    return render(request, "accounts/login.html", {"form": form})


@login_required
def select_condominio(request):
    membresias = _membresias_activas(request.user)
    if not membresias.exists() and not request.user.is_superuser:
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

    def _filtros(self):
        return (
            (self.request.GET.get("q") or "").strip(),
            (self.request.GET.get("rol") or "").strip(),
            (self.request.GET.get("estado") or "").strip(),
        )

    def get_queryset(self):
        queryset = (
            MembresiaCondominio.objects.filter(condominio=self.request.condominio_activo)
            .select_related("user")
            .prefetch_related(
                Prefetch(
                    "user__residentes",
                    queryset=Residente.objects.filter(
                        unidad__torre__condominio=self.request.condominio_activo,
                        activo=True,
                    ).select_related("unidad__torre"),
                    to_attr="residentes_condominio",
                )
            )
            .order_by("user__username")
        )

        q, rol, estado = self._filtros()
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
        elif estado == "sin_acceso":
            queryset = queryset.none()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q, rol, estado = self._filtros()
        context.update(
            {
                "q": q,
                "rol_actual": rol,
                "estado_actual": estado,
                "roles": MembresiaCondominio.Rol.choices,
            }
        )

        filas = []
        for membresia in context["membresias"]:
            residentes = getattr(membresia.user, "residentes_condominio", [])
            unidades = [
                f"{r.unidad.torre.nombre} - {r.unidad.numero}" for r in residentes
            ]
            es_residente = membresia.rol == MembresiaCondominio.Rol.RESIDENTE
            edit_url = ""
            if es_residente and residentes:
                edit_url = reverse("core:residente_acceso", args=[residentes[0].pk])
            elif not es_residente:
                edit_url = reverse("core:usuario_edit", args=[membresia.pk])
            filas.append(
                {
                    "tipo": "membresia",
                    "pk": membresia.pk,
                    "username": membresia.user.username,
                    "nombre": f"{membresia.user.first_name} {membresia.user.last_name}".strip(),
                    "email": membresia.user.email,
                    "rol_label": membresia.get_rol_display(),
                    "es_residente": es_residente,
                    "unidades": unidades,
                    "estado": "activo" if membresia.activo else "inactivo",
                    "edit_url": edit_url,
                }
            )

        # Residentes sin cuenta (sin usuario fantasma en la BD).
        if estado in ("", "sin_acceso") and rol in ("", MembresiaCondominio.Rol.RESIDENTE):
            sin_cuenta = Residente.objects.filter(
                unidad__torre__condominio=self.request.condominio_activo,
                user__isnull=True,
                activo=True,
            ).select_related("unidad__torre")
            if q:
                sin_cuenta = sin_cuenta.filter(
                    Q(nombre_completo__icontains=q)
                    | Q(telefono_principal__icontains=q)
                    | Q(unidad__numero__icontains=q)
                    | Q(unidad__torre__nombre__icontains=q)
                )
            sin_cuenta = sin_cuenta.order_by("unidad__torre__nombre", "unidad__numero", "nombre_completo")
            for residente in sin_cuenta:
                filas.append(
                    {
                        "tipo": "residente",
                        "pk": residente.pk,
                        "username": "—",
                        "nombre": residente.nombre_completo,
                        "email": "—",
                        "rol_label": "Residente / Copropietario",
                        "es_residente": True,
                        "unidades": [f"{residente.unidad.torre.nombre} - {residente.unidad.numero}"],
                        "estado": "sin_acceso",
                        "edit_url": reverse("core:residente_acceso", args=[residente.pk]),
                    }
                )

        context["filas"] = filas
        return context


class UsuarioCreateView(AdminSoloMixin, View):
    template_name = "admin_edificio/usuario_form.html"

    def get(self, request):
        form = UsuarioMembresiaForm(condominio=request.condominio_activo)
        return render(request, self.template_name, {"form": form, "creando": True})

    def post(self, request):
        form = UsuarioMembresiaForm(request.POST, condominio=request.condominio_activo)
        if form.is_valid():
            condominio = request.condominio_activo
            username = form.cleaned_data["username"].strip()
            email = form.cleaned_data["email"].strip()

            user = User.objects.filter(username=username).first()
            if user is None and email:
                user = User.objects.filter(email=email).first()

            crear_usuario = False
            if user is not None:
                if MembresiaCondominio.objects.filter(user=user, condominio=condominio).exists():
                    form.add_error("username", "Este usuario ya tiene una membresía en este condominio.")
                    return render(request, self.template_name, {"form": form, "creando": True})
            else:
                if not form.cleaned_data["password"]:
                    form.add_error("password", "La contraseña es obligatoria para crear un usuario nuevo.")
                    return render(request, self.template_name, {"form": form, "creando": True})
                crear_usuario = True

            with transaction.atomic():
                if crear_usuario:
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

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio_activo
        return kwargs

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

        condominio = self.request.condominio_activo
        with transaction.atomic():
            self.object = form.save()
            registrar_audit_log(
                condominio,
                self.request.user,
                "MEMBRESIA_ACTUALIZADA",
                f"Membresía {self.object.pk} usuario {self.object.user.username} "
                f"rol {self.object.get_rol_display()} activo {self.object.activo}",
            )
        return redirect(self.get_success_url())


class ResidenteHabilitarAccesoView(AdminSoloMixin, View):
    """Edita un residente y habilita/activa su acceso al Portal (solo ADMIN)."""

    template_name = "admin_edificio/residente_acceso_form.html"

    def _get_residente(self):
        return get_object_or_404(
            Residente,
            pk=self.kwargs["pk"],
            unidad__torre__condominio=self.request.condominio_activo,
        )

    def _initial(self, residente):
        return {
            "nombre_completo": residente.nombre_completo,
            "telefono_principal": residente.telefono_principal,
            "telefono_secundario": residente.telefono_secundario,
        }

    def get(self, request, pk):
        residente = self._get_residente()
        tiene_cuenta = residente.user_id is not None
        initial = self._initial(residente)
        if tiene_cuenta:
            membresia = MembresiaCondominio.objects.filter(
                user=residente.user,
                condominio=request.condominio_activo,
                rol=MembresiaCondominio.Rol.RESIDENTE,
            ).first()
            initial["activo"] = bool(membresia and membresia.activo)
        form = ResidenteAccesoForm(initial=initial, tiene_cuenta=tiene_cuenta)
        return render(
            request,
            self.template_name,
            {"form": form, "residente": residente, "tiene_cuenta": tiene_cuenta},
        )

    def post(self, request, pk):
        residente = self._get_residente()
        tiene_cuenta = residente.user_id is not None
        form = ResidenteAccesoForm(request.POST, tiene_cuenta=tiene_cuenta)
        if form.is_valid():
            condominio = request.condominio_activo
            with transaction.atomic():
                residente.nombre_completo = form.cleaned_data["nombre_completo"]
                residente.telefono_principal = form.cleaned_data["telefono_principal"]
                residente.telefono_secundario = form.cleaned_data["telefono_secundario"]
                residente.save(
                    update_fields=[
                        "nombre_completo",
                        "telefono_principal",
                        "telefono_secundario",
                    ]
                )

                if tiene_cuenta:
                    actualizados = MembresiaCondominio.objects.filter(
                        user=residente.user,
                        condominio=condominio,
                        rol=MembresiaCondominio.Rol.RESIDENTE,
                    ).update(activo=form.cleaned_data["activo"])
                    registrar_audit_log(
                        condominio,
                        request.user,
                        "MEMBRESIA_ACTUALIZADA",
                        f"Membresía RESIDENTE de {residente.user.username} activo={form.cleaned_data['activo']} ({actualizados})",
                    )
                else:
                    user = User.objects.create_user(
                        username=form.cleaned_data["username"].strip(),
                        email=form.cleaned_data["email"].strip(),
                        password=form.cleaned_data["password"],
                        first_name=residente.nombre_completo.split(" ")[0],
                        last_name=" ".join(residente.nombre_completo.split(" ")[1:]),
                    )
                    MembresiaCondominio.objects.create(
                        user=user,
                        condominio=condominio,
                        rol=MembresiaCondominio.Rol.RESIDENTE,
                        activo=True,
                    )
                    residente.user = user
                    residente.save(update_fields=["user"])
                    registrar_audit_log(
                        condominio,
                        request.user,
                        "USUARIO_MEMBRESIA_CREADA",
                        f"Usuario {user.username} rol RESIDENTE (Portal)",
                    )
                    registrar_audit_log(
                        condominio,
                        request.user,
                        "RESIDENTE_VINCULADO",
                        f"Residente {residente.pk} vinculado a {user.username}",
                    )
            return redirect("core:usuarios")
        return render(
            request,
            self.template_name,
            {"form": form, "residente": residente, "tiene_cuenta": tiene_cuenta},
        )
