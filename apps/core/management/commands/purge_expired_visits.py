"""Comando de anonimización/purga de datos personales (Ley N° 21.442).

Recorre cada condominio activo y anonimiza las visitas cuya antigüedad supera
`meses_retencion_datos`, registrando el evento en `AuditLog`.
"""

from dateutil.relativedelta import relativedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import Condominio
from apps.core.services import registrar_audit_log
from apps.visits.models import Visita


class Command(BaseCommand):
    help = "Anonimiza datos personales de visitas que superan el plazo de retención."

    def handle(self, *args, **options):
        for condominio in Condominio.objects.filter(activo=True):
            limite = timezone.now() - relativedelta(months=condominio.meses_retencion_datos)
            visitas = list(
                Visita.objects.filter(
                    unidad__torre__condominio=condominio,
                    fecha_ingreso__lt=limite,
                    anonimizado=False,
                )
            )

            for visita in visitas:
                visita.nombre_visitante = "ANONIMIZADO"
                visita.rut_documento = "ANONIMIZADO"
                visita.anonimizado = True
                visita.save(
                    update_fields=["nombre_visitante", "rut_documento", "anonimizado"]
                )

                estacionamiento = getattr(visita, "estacionamiento", None)
                if estacionamiento is not None and estacionamiento.patente != "ANON":
                    estacionamiento.patente = "ANON"
                    estacionamiento.save(update_fields=["patente"])

            if visitas:
                registrar_audit_log(
                    condominio,
                    None,
                    "PURGA_ANONIMIZACION",
                    f"{len(visitas)} visitas anonimizadas (Ley 21.442)",
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"{condominio.nombre}: {len(visitas)} visitas anonimizadas."
                    )
                )

        self.stdout.write(self.style.SUCCESS("Purga de datos personales completada."))
