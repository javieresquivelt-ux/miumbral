"""Tests del comando de anonimización/purga (Ley N° 21.442)."""

from datetime import timedelta

from dateutil.relativedelta import relativedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.core.models import AuditLog, Condominio
from apps.parking.models import EstacionamientoVisita
from apps.units.models import Torre, Unidad
from apps.visits.models import Visita


class PurgeCommandTests(TestCase):
    def setUp(self):
        self.condominio = Condominio.objects.create(
            nombre="Condominio A", meses_retencion_datos=12
        )
        torre = Torre.objects.create(condominio=self.condominio, nombre="Torre A")
        self.unidad = Unidad.objects.create(torre=torre, numero="101")

    def test_anonimiza_visitas_expiradas(self):
        antigua = Visita.objects.create(
            unidad=self.unidad,
            rut_documento="12.345.678-5",
            nombre_visitante="Juan Pérez",
        )
        Visita.objects.filter(pk=antigua.pk).update(
            fecha_ingreso=timezone.now() - relativedelta(months=13)
        )
        EstacionamientoVisita.objects.create(
            visita=antigua,
            condominio=self.condominio,
            patente="ABCD12",
            hora_inicio=timezone.now() - relativedelta(months=13),
            hora_limite=timezone.now() - relativedelta(months=13) + timedelta(hours=4),
        )

        reciente = Visita.objects.create(
            unidad=self.unidad,
            rut_documento="11.111.111-1",
            nombre_visitante="Ana Fuentes",
        )

        call_command("purge_expired_visits")

        antigua.refresh_from_db()
        reciente.refresh_from_db()

        self.assertTrue(antigua.anonimizado)
        self.assertEqual(antigua.nombre_visitante, "ANONIMIZADO")
        self.assertEqual(antigua.rut_documento, "ANONIMIZADO")
        antigua.estacionamiento.refresh_from_db()
        self.assertEqual(antigua.estacionamiento.patente, "ANON")

        self.assertFalse(reciente.anonimizado)
        self.assertEqual(reciente.nombre_visitante, "Ana Fuentes")

        self.assertEqual(AuditLog.objects.count(), 1)

    def test_purga_es_idempotente(self):
        visita = Visita.objects.create(
            unidad=self.unidad,
            rut_documento="12.345.678-5",
            nombre_visitante="Juan Pérez",
        )
        Visita.objects.filter(pk=visita.pk).update(
            fecha_ingreso=timezone.now() - relativedelta(months=13)
        )

        call_command("purge_expired_visits")
        call_command("purge_expired_visits")

        self.assertEqual(AuditLog.objects.count(), 1)
        visita.refresh_from_db()
        self.assertTrue(visita.anonimizado)
