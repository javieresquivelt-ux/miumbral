"""Formularios de cuentas (login y gestión de membresías)."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

from .models import MembresiaCondominio

User = get_user_model()

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-400 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-500 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)

# Los residentes se crean en Unidades; aquí solo se gestiona el equipo operativo.
ROLES_OPERATIVOS = [
    (MembresiaCondominio.Rol.ADMIN, MembresiaCondominio.Rol.ADMIN.label),
    (MembresiaCondominio.Rol.CONSERJE, MembresiaCondominio.Rol.CONSERJE.label),
    (MembresiaCondominio.Rol.COMITE, MembresiaCondominio.Rol.COMITE.label),
]


class LoginForm(AuthenticationForm):
    """Formulario de inicio de sesión con etiquetas y estilos operativos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"autofocus": True, "placeholder": "Usuario", "class": INPUT_CLASSES}
        )
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Contraseña", "class": INPUT_CLASSES}
        )


class UsuarioMembresiaForm(forms.Form):
    """Crea un usuario nuevo o vincula uno existente al equipo operativo del condominio."""

    username = forms.CharField(max_length=150, label="Nombre de usuario")
    first_name = forms.CharField(max_length=150, required=False, label="Nombre")
    last_name = forms.CharField(max_length=150, required=False, label="Apellido")
    email = forms.EmailField(required=False, label="Correo")
    password = forms.CharField(
        widget=forms.PasswordInput(render_value=True),
        required=False,
        label="Contraseña (solo para usuario nuevo)",
        help_text="Déjala en blanco si el usuario ya existe.",
    )
    rol = forms.ChoiceField(choices=ROLES_OPERATIVOS, label="Rol")

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)


class MembresiaRolForm(forms.ModelForm):
    """Edita el rol y el estado activo de una membresía del equipo operativo."""

    class Meta:
        model = MembresiaCondominio
        fields = ["rol", "activo"]

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].choices = ROLES_OPERATIVOS
        self.fields["rol"].widget.attrs.setdefault("class", INPUT_CLASSES)


class ResidenteAccesoForm(forms.Form):
    """Edita un residente y habilita/activa su acceso al Portal Residente."""

    nombre_completo = forms.CharField(max_length=150, label="Nombre completo")
    telefono_principal = forms.CharField(max_length=20, label="Teléfono principal")
    telefono_secundario = forms.CharField(max_length=20, required=False, label="Teléfono secundario")
    username = forms.CharField(max_length=150, required=False, label="Usuario de acceso")
    email = forms.EmailField(required=False, label="Correo")
    password = forms.CharField(
        widget=forms.PasswordInput(render_value=True),
        required=False,
        label="Contraseña inicial",
    )
    activo = forms.BooleanField(required=False, initial=True, label="Membresía activa")

    def __init__(self, *args, tiene_cuenta=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.tiene_cuenta = tiene_cuenta
        if tiene_cuenta:
            del self.fields["username"]
            del self.fields["email"]
            del self.fields["password"]
        else:
            del self.fields["activo"]
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)

    def clean(self):
        cleaned = super().clean()
        if self.tiene_cuenta:
            return cleaned
        username = (cleaned.get("username") or "").strip()
        if not username:
            self.add_error("username", "El usuario de acceso es obligatorio.")
        elif User.objects.filter(username=username).exists():
            self.add_error("username", "Ese nombre de usuario ya existe; elige otro.")
        if not (cleaned.get("password") or ""):
            self.add_error("password", "La contraseña inicial es obligatoria.")
        return cleaned
