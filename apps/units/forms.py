"""Formularios de unidades, torres y residentes."""

from django import forms

from .models import Residente, Torre, Unidad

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
        self.fields["user"].required = False
        _estilizar(self)


class ResidentePhoneForm(forms.ModelForm):
    class Meta:
        model = Residente
        fields = ["nombre_completo", "telefono_principal", "telefono_secundario"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)
