"""Vistas de autenticación y selector de comunidad (multi-tenant)."""

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse

from .forms import LoginForm
from .models import MembresiaCondominio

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
