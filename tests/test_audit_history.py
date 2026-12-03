"""Tests del módulo de trazabilidad e historial (ADMIN y COMITE)."""

import csv
import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import MembresiaCondominio
from apps.core.models import AuditLog, Condominio
from apps.parking.models import EstacionamientoVisita
from apps.units.models import Residente, Torre, Unidad
from apps.visits.models import Visita

User = get_user_model()


class AuditHistoryTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")

        self.admin = User.objects.create_user(username="adminA", password="pass12345")
        self.conserje = User.objects.create_user(username="conserjeA", password="pass12345")
        self.comite = User.objects.create_user(username="comiteA", password="pass12345")
        self.residente = User.objects.create_user(username="residenteA", password="pass12345")

        MembresiaCondominio.objects.create(user=self.admin, condominio=self.c1, rol="ADMIN")
        MembresiaCondominio.objects.create(user=self.conserje, condominio=self.c1, rol="CONSERJE")
        MembresiaCondominio.objects.create(user=self.comite, condominio=self.c1, rol="COMITE")
        MembresiaCondominio.objects.create(user=self.residente, condominio=self.c1, rol="RESIDENTE")

        self.torre = Torre.objects.create(condominio=self.c1, nombre="Torre A")
        self.unidad = Unidad.objects.create(torre=self.torre, numero="101")
        Residente.objects.create(unidad=self.unidad, nombre_completo="Juan Pérez", telefono_principal="9")

        # Torre/unidad en c2 para anti-IDOR
        torre_b = Torre.objects.create(condominio=self.c2, nombre="Torre B")
        self.unidad_b = Unidad.objects.create(torre=torre_b, numero="202")

    def _login(self, user, condominio):
        self.client.login(username=user.username, password="pass12345")
        session = self.client.session
        session["condominio_id"] = condominio.id
        session.save()

    def _visita(self, nombre="María", con_estacionamiento=False, excedido=False, condominio=None, unidad=None, anonimizado=False):
        u = unidad or self.unidad
        visita = Visita.objects.create(
            unidad=u,
            rut_documento="12.345.678-5",
            nombre_visitante=nombre,
            tipo_visita="RESIDENTE",
            anonimizado=anonimizado,
        )
        if anonimizado:
            Visita.objects.filter(pk=visita.pk).update(nombre_visitante="ANONIMIZADO", rut_documento="ANONIMIZADO")
        if con_estacionamiento:
            ahora = timezone.now()
            EstacionamientoVisita.objects.create(
                visita=visita,
                condominio=u.condominio,
                patente="ABCD12",
                numero_box="03",
                hora_inicio=ahora - timedelta(hours=5),
                hora_limite=ahora - timedelta(hours=1),
                tiempo_excedido=excedido,
            )
        return visita

    def test_admin_accede_y_ve_trazabilidad(self):
        self._visita(nombre="María", con_estacionamiento=True, excedido=True)
        self._visita(nombre="Pedro", con_estacionamiento=False)
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("María", content)
        self.assertIn("Pedro", content)
        self.assertIn("Sin estacionamiento", content)
        self.assertIn("TIEMPO EXCEDIDO", content)

    def test_filtro_excedidos(self):
        self._visita(nombre="María", con_estacionamiento=True, excedido=True)
        self._visita(nombre="Pedro", con_estacionamiento=False)
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"), {"estacionamiento": "excedidos"})
        content = response.content.decode()
        self.assertIn("María", content)
        self.assertNotIn("Pedro", content)

    def test_visita_anonimizada_se_muestra(self):
        self._visita(nombre="María", anonimizado=True)
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"))
        content = response.content.decode()
        self.assertIn("ANONIMIZADO", content)
        self.assertNotIn("12.345.678-5", content)

    def test_aislamiento_anti_idor(self):
        self._visita(nombre="De Otro Condominio", unidad=self.unidad_b)
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"))
        self.assertNotIn("De Otro Condominio", response.content.decode())

    def test_rbac(self):
        for user in (self.conserje, self.residente):
            self._login(user, self.c1)
            self.assertEqual(self.client.get(reverse("core:actividad_visitas")).status_code, 403)

    def test_comite_lee_actividad_y_post_405(self):
        self._login(self.comite, self.c1)
        self.assertEqual(self.client.get(reverse("core:actividad_visitas")).status_code, 200)
        self.assertEqual(self.client.post(reverse("core:actividad_visitas")).status_code, 405)

    def test_comite_login_redirige_a_actividad(self):
        # Login real (vista de login) para verificar el redirect por rol.
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "comiteA", "password": "pass12345"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("core:actividad_visitas"), response.url)

    def test_fecha_invalida_no_rompe(self):
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"), {"desde": "no-es-fecha"})
        self.assertEqual(response.status_code, 200)

    def test_paginacion_separada(self):
        for i in range(30):
            self._visita(nombre=f"Visitante {i}")
        self._login(self.admin, self.c1)
        response = self.client.get(reverse("core:actividad_visitas"), {"page": 2})
        self.assertEqual(response.status_code, 200)
        # log_page no afecta a las visitas
        response2 = self.client.get(reverse("core:actividad_visitas"), {"log_page": 2})
        self.assertEqual(response2.status_code, 200)

    def _csv(self, user, params=None):
        self._login(user, self.c1)
        response = self.client.get(reverse("core:actividad_export_csv"), params or {})
        content = response.content.decode("utf-8-sig")
        return response, list(csv.reader(io.StringIO(content)))

    def test_export_csv_admin_y_comite(self):
        self._visita(nombre="María", con_estacionamiento=True, excedido=True)
        for user in (self.admin, self.comite):
            response, filas = self._csv(user)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
            self.assertIn("text/csv", response["Content-Type"])
            self.assertIn("attachment;", response["Content-Disposition"])
            self.assertEqual(filas[0][2], "Visitante")
            nombres = [f[2] for f in filas[1:]]
            self.assertIn("María", nombres)
            self.assertNotIn("EXPORTACION_CSV_ACTIVIDAD", str(filas))

    def test_export_csv_respeta_filtros_y_sin_paginacion(self):
        for i in range(30):
            self._visita(nombre=f"Visitante {i:02d}")
        response, filas = self._csv(self.admin, {"q": "Visitante 07"})
        self.assertEqual(response.status_code, 200)
        nombres = [f[2] for f in filas[1:]]
        self.assertEqual(nombres, ["Visitante 07"])

    def test_export_csv_sanitiza_injection(self):
        self._visita(nombre="=CMD|'/c calc'!A1")
        response, filas = self._csv(self.admin)
        nombres = [f[2] for f in filas[1:]]
        self.assertIn("'=CMD|'/c calc'!A1", nombres)

    def test_export_csv_anti_idor_y_rbac(self):
        self._visita(nombre="De Otro Condominio", unidad=self.unidad_b)
        response, filas = self._csv(self.admin)
        self.assertNotIn("De Otro Condominio", [f[2] for f in filas[1:]])

        self._login(self.conserje, self.c1)
        self.assertEqual(self.client.get(reverse("core:actividad_export_csv")).status_code, 403)
        self._login(self.residente, self.c1)
        self.assertEqual(self.client.get(reverse("core:actividad_export_csv")).status_code, 403)
