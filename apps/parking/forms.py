"""Formularios del mantenedor de estacionamientos (solo ADMIN)."""

from django import forms

from .models import Estacionamiento

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-500 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)


class EstacionamientoForm(forms.ModelForm):
    class Meta:
        model = Estacionamiento
        fields = ["numero", "ubicacion", "bloqueado", "motivo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ubicacion"].required = False
        self.fields["motivo"].help_text = "Obligatorio cuando el espacio está bloqueado."
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs.setdefault("class", INPUT_CLASSES)

    def clean(self):
        cleaned = super().clean()
        motivo = (cleaned.get("motivo") or "").strip()
        if cleaned.get("bloqueado") and not motivo:
            self.add_error("motivo", "El motivo es obligatorio cuando el espacio está bloqueado.")
        if not cleaned.get("bloqueado"):
            cleaned["motivo"] = ""
        return cleaned
