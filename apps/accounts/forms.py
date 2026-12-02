"""Formularios de cuentas (login y gestión de membresías)."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q

from apps.units.models import Residente

from .models import MembresiaCondominio

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-400 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-500 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)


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


def _label_residente(residente):
    return f"{residente.nombre_completo} — {residente.unidad.torre.nombre} - {residente.unidad.numero}"


class UsuarioMembresiaForm(forms.Form):
    """Crea un usuario nuevo o vincula uno existente a una membresía del condominio."""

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
    rol = forms.ChoiceField(choices=MembresiaCondominio.Rol.choices, label="Rol")
    residente_vincular = forms.ModelChoiceField(
        queryset=Residente.objects.none(),
        required=False,
        label="Vincular a residente / unidad (opcional)",
        empty_label="Sin vincular por ahora",
    )

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        if condominio is not None:
            self.fields["residente_vincular"].queryset = Residente.objects.filter(
                unidad__torre__condominio=condominio,
                activo=True,
                user__isnull=True,
            ).select_related("unidad__torre")
            self.fields["residente_vincular"].label_from_instance = _label_residente
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)


class MembresiaRolForm(forms.ModelForm):
    """Edita el rol y el estado activo de una membresía."""

    residente_vincular = forms.ModelChoiceField(
        queryset=Residente.objects.none(),
        required=False,
        label="Vincular a residente / unidad (opcional)",
        empty_label="Sin vincular por ahora",
    )

    class Meta:
        model = MembresiaCondominio
        fields = ["rol", "activo"]

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].widget.attrs.setdefault("class", INPUT_CLASSES)
        self.fields["residente_vincular"].widget.attrs.setdefault("class", INPUT_CLASSES)

        if condominio is not None:
            filtro = Q(unidad__torre__condominio=condominio, activo=True, user__isnull=True)
            if self.instance and self.instance.user_id:
                filtro |= Q(unidad__torre__condominio=condominio, user=self.instance.user)
            self.fields["residente_vincular"].queryset = (
                Residente.objects.filter(filtro).select_related("unidad__torre").distinct()
            )
            self.fields["residente_vincular"].label_from_instance = _label_residente

            if self.instance and self.instance.user_id:
                vinculado = Residente.objects.filter(
                    unidad__torre__condominio=condominio, user=self.instance.user
                ).first()
                if vinculado:
                    self.fields["residente_vincular"].initial = vinculado.pk
