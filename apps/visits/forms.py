"""Formularios del libro de visitas y pre-autorizaciones."""

from django import forms

from apps.core.validators import formatear_rut, validar_rut_chileno
from apps.units.models import Unidad

from .models import PreAutorizacion, Visita

INPUT_CLASSES = (
    "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm "
    "dark:border-slate-600 dark:bg-slate-700 dark:text-slate-100"
)


def _estilizar(form):
    for field in form.fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            continue
        field.widget.attrs.setdefault("class", INPUT_CLASSES)


class VisitaForm(forms.ModelForm):
    patente = forms.CharField(max_length=12, required=False, label="Patente (vehículo de visita)")
    numero_box = forms.CharField(max_length=15, required=False, label="Box de estacionamiento")

    class Meta:
        model = Visita
        fields = [
            "unidad",
            "tipo_documento",
            "rut_documento",
            "nombre_visitante",
            "tipo_visita",
            "empresa_proveedora",
            "especialidad",
            "estado_autorizacion",
            "autorizado_por_nombre",
        ]

    def __init__(self, *args, condominio=None, **kwargs):
        super().__init__(*args, **kwargs)
        if condominio is not None:
            self.fields["unidad"].queryset = Unidad.objects.filter(
                torre__condominio=condominio
            ).select_related("torre")
        self.fields["unidad"].widget.attrs["autofocus"] = True
        self.fields["estado_autorizacion"].required = False
        self.fields["autorizado_por_nombre"].required = False
        _estilizar(self)

    def clean_rut_documento(self):
        rut = self.cleaned_data.get("rut_documento", "").strip()
        if self.cleaned_data.get("tipo_documento") == Visita.TipoDocumento.RUT:
            if not validar_rut_chileno(rut):
                raise forms.ValidationError("RUT inválido (dígito verificador no corresponde).")
            return formatear_rut(rut)
        return rut


class PreAutorizacionForm(forms.ModelForm):
    class Meta:
        model = PreAutorizacion
        fields = ["rut_visitante", "nombre_visitante", "fecha_programada"]
        widgets = {"fecha_programada": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)

    def clean_rut_visitante(self):
        rut = self.cleaned_data.get("rut_visitante", "").strip()
        if not validar_rut_chileno(rut):
            raise forms.ValidationError("RUT inválido.")
        return formatear_rut(rut)
