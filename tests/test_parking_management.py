"""Tests del mantenedor de estacionamientos (solo ADMIN) e impacto en capacidad."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import MembresiaCondominio
from apps.core.models import AuditLog, Condominio
from apps.parking.models import Estacionamiento
from apps.parking.services import capacidad_operativa, cupos_libres

User = get_user_model()


class ParkingManagementTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(
            nombre="Condominio A", capacidad_estacionamientos_total=10
        )
        self.c2 = Condominio.objects.create(
            nombre="Condominio B", capacidad_estacionamientos_total=5
        )

        self.admin = User.objects.create_user(username="adminA", password="pass12345")
        self.admin_b = User.objects.create_user(username="adminB", password="pass12345")
        self.conserje = User.objects.create_user(username="conserjeA", password="pass12345")
        self.comite = User.objects.create_user(username="comiteA", password="pass12345")
        self.residente = User.objects.create_user(username="residenteA", password="pass12345")

        MembresiaCondominio.objects.create(user=self.admin, condominio=self.c1, rol="ADMIN")
        MembresiaCondominio.objects.create(user=self.admin_b, condominio=self.c2, rol="ADMIN")
        MembresiaCondominio.objects.create(user=self.conserje, condominio=self.c1, rol="CONSERJE")
        MembresiaCondominio.objects.create(user=self.comite, condominio=self.c1, rol="COMITE")
        MembresiaCondominio.objects.create(user=self.residente, condominio=self.c1, rol="RESIDENTE")

    def _login(self, user, condominio):
        self.client.login(username=user.username, password="pass12345")
        session = self.client.session
        session["condominio_id"] = condominio.id
        session.save()

    def test_listado_aislado_por_condominio(self):
        Estacionamiento.objects.create(condominio=self.c1, numero="V-01")
        Estacionamiento.objects.create(condominio=self.c2, numero="V-99")
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("parking:estacionamientos_list"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("V-01", content)
        self.assertNotIn("V-99", content)

    def test_roles_no_admin_bloqueados(self):
        for user in (self.conserje, self.comite, self.residente):
            self._login(user, self.c1)
            response = self.client.get(reverse("parking:estacionamientos_list"))
            self.assertEqual(response.status_code, 403)

    def test_crear_espacio_valido_y_audit(self):
        self._login(self.admin, self.c1)
        response = self.client.post(
            reverse("parking:estacionamiento_create"),
            {"numero": "V-02", "ubicacion": "Subterráneo -1", "bloqueado": "", "motivo": ""},
        )
        self.assertEqual(response.status_code, 302)
        espacio = Estacionamiento.objects.get(condominio=self.c1, numero="V-02")
        self.assertFalse(espacio.bloqueado)
        self.assertEqual(espacio.motivo, "")
        self.assertTrue(AuditLog.objects.filter(accion="ESTACIONAMIENTO_CREADO").exists())

    def test_motivo_obligatorio_si_bloqueado_y_limpio_si_no(self):
        self._login(self.admin, self.c1)
        response = self.client.post(
            reverse("parking:estacionamiento_create"),
            {"numero": "V-03", "ubicacion": "", "bloqueado": "on", "motivo": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Estacionamiento.objects.filter(numero="V-03").exists())

        response = self.client.post(
            reverse("parking:estacionamiento_create"),
            {"numero": "V-03", "ubicacion": "", "bloqueado": "", "motivo": "motivo viejo"},
        )
        self.assertEqual(response.status_code, 302)
        espacio = Estacionamiento.objects.get(numero="V-03")
        self.assertFalse(espacio.bloqueado)
        self.assertEqual(espacio.motivo, "")

    def test_bloqueo_estructural_descuenta_capacidad_y_se_revierte(self):
        espacio = Estacionamiento.objects.create(
            condominio=self.c1, numero="V-04", bloqueado=True, motivo="mantención"
        )
        self.assertEqual(capacidad_operativa(self.c1), 9)
        self.assertEqual(cupos_libres(self.c1), 9)

        espacio.bloqueado = False
        espacio.motivo = ""
        espacio.save(update_fields=["bloqueado", "motivo"])
        self.assertEqual(capacidad_operativa(self.c1), 10)
        self.assertEqual(cupos_libres(self.c1), 10)

    def test_api_status_refleja_bloqueo_estructural(self):
        from rest_framework.test import APIClient

        Estacionamiento.objects.create(
            condominio=self.c1, numero="V-05", bloqueado=True, motivo="ascensor"
        )
        client = APIClient()
        client.login(username="adminA", password="pass12345")
        session = client.session
        session["condominio_id"] = self.c1.id
        session.save()
        data = client.get(reverse("parking:status")).json()
        self.assertEqual(data["capacidad_operativa"], 9)
        self.assertEqual(data["cupos_libres"], 9)

    def test_editar_y_eliminar_aislado_y_audit(self):
        espacio = Estacionamiento.objects.create(condominio=self.c1, numero="V-06")
        self._login(self.admin, self.c1)
        response = self.client.post(
            reverse("parking:estacionamiento_update", args=[espacio.pk]),
            {"numero": "V-06", "ubicacion": "Acceso Norte", "bloqueado": "on", "motivo": "pintura"},
        )
        self.assertEqual(response.status_code, 302)
        espacio.refresh_from_db()
        self.assertTrue(espacio.bloqueado)

        response = self.client.post(reverse("parking:estacionamiento_delete", args=[espacio.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Estacionamiento.objects.filter(pk=espacio.pk).exists())
        self.assertTrue(AuditLog.objects.filter(accion="ESTACIONAMIENTO_ELIMINADO").exists())

    def test_editar_otro_condominio_404(self):
        espacio = Estacionamiento.objects.create(condominio=self.c2, numero="V-99")
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("parking:estacionamiento_update", args=[espacio.pk]))
        self.assertEqual(response.status_code, 404)

    def test_numero_unico_por_condominio(self):
        from django.db import IntegrityError, transaction

        Estacionamiento.objects.create(condominio=self.c1, numero="V-07")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Estacionamiento.objects.create(condominio=self.c1, numero="V-07")
