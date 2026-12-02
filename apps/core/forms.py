"""Formularios del núcleo (configuración de condominio)."""

from django import forms

from .models import Condominio

INPUT_CLASSES = (
    "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm "
    "dark:border-slate-600 dark:bg-slate-700 dark:text-slate-100"
)


class CondominioConfigForm(forms.ModelForm):
    class Meta:
        model = Condominio
        fields = ["capacidad_estacionamientos_total", "meses_retencion_datos"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)
