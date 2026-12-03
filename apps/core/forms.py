"""Formularios del núcleo (configuración de condominio)."""

from django import forms

from .models import Condominio

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-500 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)


class CondominioConfigForm(forms.ModelForm):
    class Meta:
        model = Condominio
        fields = ["meses_retencion_datos"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)


class CondominioPlataformaForm(forms.ModelForm):
    """Alta/edición de condominios desde el mantenedor de plataforma."""

    class Meta:
        model = Condominio
        fields = ["nombre", "direccion", "meses_retencion_datos"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["direccion"].required = False
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", INPUT_CLASSES)

    def clean_nombre(self):
        nombre = (self.cleaned_data.get("nombre") or "").strip()
        queryset = Condominio.objects.filter(nombre__iexact=nombre)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("Ya existe un condominio con ese nombre.")
        return nombre
