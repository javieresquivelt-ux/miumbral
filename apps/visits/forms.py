"""Formularios del libro de visitas y pre-autorizaciones."""

from django import forms

from apps.core.validators import extraer_rut_desde_input, formatear_rut, validar_rut_chileno
from apps.parking.models import Estacionamiento
from apps.units.models import Unidad

from .models import PreAutorizacion, Visita

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-500 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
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
        self.condominio = condominio
        if condominio is not None:
            self.fields["unidad"].queryset = Unidad.objects.filter(
                torre__condominio=condominio
            ).select_related("torre")
        self.fields["unidad"].widget.attrs["autofocus"] = True
        self.fields["estado_autorizacion"].required = False
        self.fields["autorizado_por_nombre"].required = False
        _estilizar(self)

    def clean_rut_documento(self):
        tipo = self.cleaned_data.get("tipo_documento")
        if tipo in (Visita.TipoDocumento.RUT, Visita.TipoDocumento.QR_CI_CHILE):
            rut = extraer_rut_desde_input(self.cleaned_data.get("rut_documento", ""))
            if not rut:
                raise forms.ValidationError("RUT inválido (dígito verificador no corresponde).")
            return rut
        return self.cleaned_data.get("rut_documento", "").strip()

    def clean(self):
        cleaned = super().clean()
        numero_box = (cleaned.get("numero_box") or "").strip()
        patente = (cleaned.get("patente") or "").strip()

        if numero_box and not patente:
            self.add_error(
                "patente",
                "Debes ingresar la patente del vehículo para asignar un estacionamiento.",
            )

        if numero_box and self.condominio is not None:
            bloqueado = Estacionamiento.objects.filter(
                condominio=self.condominio,
                numero__iexact=numero_box,
                bloqueado=True,
            ).first()
            if bloqueado:
                self.add_error(
                    "numero_box",
                    f"El box {numero_box} está bloqueado ({bloqueado.motivo or 'sin motivo'}).",
                )
        return cleaned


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
