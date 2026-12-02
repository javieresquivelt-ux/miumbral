"""Tests de la API de estacionamientos y checkout de visitas (DRF)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import MembresiaCondominio
from apps.core.models import Condominio
from apps.parking.models import BloqueoEstacionamiento, EstacionamientoVisita
from apps.units.models import Torre, Unidad
from apps.visits.models import Visita

User = get_user_model()


class ParkingApiTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(
            nombre="Condominio A", capacidad_estacionamientos_total=10
        )
        self.c2 = Condominio.objects.create(
            nombre="Condominio B", capacidad_estacionamientos_total=5
        )

        self.conserje = User.objects.create_user(username="conserjeA", password="pass12345")
        self.comite = User.objects.create_user(username="comiteA", password="pass12345")
        self.residente = User.objects.create_user(username="residenteA", password="pass12345")
        self.conserje_b = User.objects.create_user(username="conserjeB", password="pass12345")

        MembresiaCondominio.objects.create(user=self.conserje, condominio=self.c1, rol="CONSERJE")
        MembresiaCondominio.objects.create(user=self.comite, condominio=self.c1, rol="COMITE")
        MembresiaCondominio.objects.create(user=self.residente, condominio=self.c1, rol="RESIDENTE")
        MembresiaCondominio.objects.create(user=self.conserje_b, condominio=self.c2, rol="CONSERJE")

        self.torre_a = Torre.objects.create(condominio=self.c1, nombre="Torre A")
        self.unidad_a = Unidad.objects.create(torre=self.torre_a, numero="402")

    def _client(self, user, condominio):
        client = APIClient()
        client.login(username=user.username, password="pass12345")
        session = client.session
        session["condominio_id"] = condominio.id
        session.save()
        return client

    def test_status_ok(self):
        client = self._client(self.conserje, self.c1)
        response = client.get(reverse("parking:status"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["capacidad_total"], 10)
        self.assertEqual(data["cupos_libres"], 10)

    def test_status_requiere_rol_operativo(self):
        client = self._client(self.residente, self.c1)
        response = client.get(reverse("parking:status"))
        self.assertEqual(response.status_code, 403)

    def test_comite_puede_leer_pero_no_escribir(self):
        client = self._client(self.comite, self.c1)
        self.assertEqual(client.get(reverse("parking:status")).status_code, 200)
        response = client.post(
            reverse("parking:blocks"),
            {"cantidad_bloqueada": 2, "motivo": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_crear_bloqueo_reduce_operativa(self):
        client = self._client(self.conserje, self.c1)
        response = client.post(
            reverse("parking:blocks"),
            {"cantidad_bloqueada": 3, "motivo": "mantención"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        data = client.get(reverse("parking:status")).json()
        self.assertEqual(data["bloqueados_mantencion"], 3)
        self.assertEqual(data["capacidad_operativa"], 7)

    def test_patch_bloqueo_aislado_404(self):
        bloqueo = BloqueoEstacionamiento.objects.create(
            condominio=self.c1, cantidad_bloqueada=2, motivo="x"
        )
        client = self._client(self.conserje_b, self.c2)
        response = client.patch(
            reverse("parking:blocks_detail", args=[bloqueo.id]),
            {"activo": False},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_visitas_activas_y_checkout(self):
        client = self._client(self.conserje, self.c1)
        visita = Visita.objects.create(
            unidad=self.unidad_a,
            registrado_por=self.conserje,
            rut_documento="12.345.678-5",
            nombre_visitante="Juan",
            tipo_visita="RESIDENTE",
        )
        ahora = timezone.now()
        EstacionamientoVisita.objects.create(
            visita=visita,
            condominio=self.c1,
            patente="ABCD12",
            hora_inicio=ahora,
            hora_limite=ahora + timedelta(hours=4),
        )
        response = client.get(reverse("visits_api:active"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

        response = client.post(reverse("visits_api:checkout", args=[visita.id]))
        self.assertEqual(response.status_code, 200)
        visita.refresh_from_db()
        self.assertIsNotNone(visita.fecha_salida)

    def test_checkout_excedido_marca_tiempo(self):
        client = self._client(self.conserje, self.c1)
        visita = Visita.objects.create(
            unidad=self.unidad_a,
            registrado_por=self.conserje,
            rut_documento="12.345.678-5",
            nombre_visitante="Juan",
            tipo_visita="RESIDENTE",
        )
        ahora = timezone.now()
        EstacionamientoVisita.objects.create(
            visita=visita,
            condominio=self.c1,
            patente="ZZZZ99",
            hora_inicio=ahora - timedelta(hours=5),
            hora_limite=ahora - timedelta(hours=1),
        )
        response = client.post(reverse("visits_api:checkout", args=[visita.id]))
        self.assertEqual(response.status_code, 200)
        estacionamiento = visita.estacionamiento
        estacionamiento.refresh_from_db()
        self.assertTrue(estacionamiento.tiempo_excedido)

    def test_visita_vehicular_sin_cupos(self):
        self.c1.capacidad_estacionamientos_total = 0
        self.c1.save(update_fields=["capacidad_estacionamientos_total"])
        client = self._client(self.conserje, self.c1)
        response = client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "Juan",
                "tipo_visita": "RESIDENTE",
                "patente": "ABCD12",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Visita.objects.count(), 0)
