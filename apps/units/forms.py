"""Formularios de unidades, torres y residentes."""

from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.accounts.models import MembresiaCondominio

from .models import Residente, Torre, Unidad

User = get_user_model()

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-400 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-500 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)


def _estilizar(form):
    for field in form.fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            continue
        field.widget.attrs.setdefault("class", INPUT_CLASSES)


class TorreForm(forms.ModelForm):
    class Meta:
        model = Torre
        fields = ["nombre"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)


class UnidadForm(forms.ModelForm):
    class Meta:
        model = Unidad
        fields = ["torre", "numero", "tipo"]

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        if condominio is not None:
            self.fields["torre"].queryset = Torre.objects.filter(condominio=condominio)
        _estilizar(self)


class ResidenteForm(forms.ModelForm):
    class Meta:
        model = Residente
        fields = [
            "unidad",
            "user",
            "nombre_completo",
            "telefono_principal",
            "telefono_secundario",
            "activo",
        ]

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        if condominio is not None:
            self.fields["unidad"].queryset = Unidad.objects.filter(
                torre__condominio=condominio
            ).select_related("torre")
            self.fields["user"].queryset = self._usuarios_residentes(condominio)
            self._preseleccionar_residente(condominio)

        self.fields["user"].required = False
        self.fields["user"].label = "Cuenta de acceso (Portal Residente)"
        self.fields["user"].help_text = (
            "Opcional: cuenta que podrá ver las visitas de este departamento en el Portal Residente."
        )
        self.fields["user"].empty_label = "Sin cuenta (solo teléfono para conserjería)"

        # Alta opcional de cuenta de acceso al Portal (solo si no hay user vinculado).
        if self.instance.user_id is None:
            self.fields["crear_acceso_portal"] = forms.BooleanField(
                required=False,
                initial=False,
                label="Crear acceso al Portal (rol Residente / Copropietario)",
            )
            self.fields["nuevo_username"] = forms.CharField(
                required=False, max_length=150, label="Usuario de acceso"
            )
            self.fields["nuevo_email"] = forms.EmailField(
                required=False, label="Correo electrónico (opcional)"
            )
            self.fields["nueva_password"] = forms.CharField(
                required=False, widget=forms.PasswordInput, label="Contraseña inicial"
            )

        _estilizar(self)

    def _usuarios_residentes(self, condominio):
        filtro = Q(
            membresias__condominio=condominio,
            membresias__activo=True,
            membresias__rol=MembresiaCondominio.Rol.RESIDENTE,
        )
        # En edición, conservar el usuario actual aunque ya no cumpla el filtro.
        if self.instance and self.instance.user_id:
            filtro |= Q(pk=self.instance.user_id)
        return User.objects.filter(filtro).distinct()

    def _preseleccionar_residente(self, condominio):
        # Solo al crear; con exactamente un candidato se preselecciona.
        if self.instance and self.instance.pk is not None:
            return
        candidatos = User.objects.filter(
            membresias__condominio=condominio,
            membresias__activo=True,
            membresias__rol=MembresiaCondominio.Rol.RESIDENTE,
        ).distinct()
        if candidatos.count() == 1:
            self.fields["user"].initial = candidatos.first().pk

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("crear_acceso_portal"):
            return cleaned

        if cleaned.get("user"):
            self.add_error("user", "No selecciones una cuenta existente si vas a crear una nueva.")

        username = (cleaned.get("nuevo_username") or "").strip()
        if not username:
            self.add_error("nuevo_username", "El usuario de acceso es obligatorio.")
        elif User.objects.filter(username=username).exists():
            self.add_error("nuevo_username", "Ese nombre de usuario ya está en uso.")

        if not (cleaned.get("nueva_password") or ""):
            self.add_error("nueva_password", "La contraseña inicial es obligatoria.")

        return cleaned


class ResidentePhoneForm(forms.ModelForm):
    class Meta:
        model = Residente
        fields = ["nombre_completo", "telefono_principal", "telefono_secundario"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)
