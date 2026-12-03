"""Tests del flujo de visitas en conserjería (registro, RUT, pre-autorización,
validación cruzada y aislamiento/RBAC)."""

from datetime import timedelta

from dateutil.relativedelta import relativedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import MembresiaCondominio
from apps.core.models import Condominio
from apps.core.validators import extraer_rut_desde_input
from apps.parking.models import Estacionamiento, EstacionamientoVisita
from apps.units.models import Residente, Torre, Unidad
from apps.visits.models import PreAutorizacion, Visita

User = get_user_model()


class VisitaFlowTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")

        self.conserje = User.objects.create_user(username="conserjeA", password="pass12345")
        self.residente_user = User.objects.create_user(username="residenteA", password="pass12345")
        self.conserje_b = User.objects.create_user(username="conserjeB", password="pass12345")

        MembresiaCondominio.objects.create(user=self.conserje, condominio=self.c1, rol="CONSERJE")
        MembresiaCondominio.objects.create(user=self.residente_user, condominio=self.c1, rol="RESIDENTE")
        MembresiaCondominio.objects.create(user=self.conserje_b, condominio=self.c2, rol="CONSERJE")

        self.torre_a = Torre.objects.create(condominio=self.c1, nombre="Torre A")
        self.torre_b = Torre.objects.create(condominio=self.c2, nombre="Torre B")
        self.unidad_a = Unidad.objects.create(torre=self.torre_a, numero="402")
        self.unidad_b = Unidad.objects.create(torre=self.torre_b, numero="101")
        self.residente = Residente.objects.create(
            unidad=self.unidad_a,
            user=self.residente_user,
            nombre_completo="Juan Pérez",
            telefono_principal="912345678",
        )

    def _login(self, user, condominio):
        self.client.login(username=user.username, password="pass12345")
        session = self.client.session
        session["condominio_id"] = condominio.id
        session.save()

    def test_conserje_registra_visita_peatonal(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "María González",
                "tipo_visita": "RESIDENTE",
                "estado_autorizacion": "AUTORIZADO_LLAMADA",
                "autorizado_por_nombre": "Juan Pérez",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Visita.objects.count(), 1)
        visita = Visita.objects.first()
        self.assertEqual(visita.estado_autorizacion, "AUTORIZADO_LLAMADA")
        self.assertEqual(visita.registrado_por, self.conserje)

    def test_rut_invalido_rechazado(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-4",
                "nombre_visitante": "Visitante Inválido",
                "tipo_visita": "RESIDENTE",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Visita.objects.count(), 0)

    def test_error_rut_invalido_renderiza_alert_y_field_error(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-4",
                "nombre_visitante": "Visitante Inválido",
                "tipo_visita": "RESIDENTE",
            },
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('role="alert"', content)
        self.assertIn("field-error", content)
        self.assertIn("dígito verificador no corresponde", content)
        self.assertNotIn('<ul class="errorlist"', content)

    def test_consumo_preautorizacion(self):
        self._login(self.conserje, self.c1)
        pre = PreAutorizacion.objects.create(
            unidad=self.unidad_a,
            creado_por=self.residente_user,
            rut_visitante="12.345.678-5",
            nombre_visitante="María González",
            fecha_programada=timezone.localdate(),
        )
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "123456785",
                "nombre_visitante": "María González",
                "tipo_visita": "RESIDENTE",
            },
        )
        self.assertEqual(response.status_code, 302)
        visita = Visita.objects.first()
        self.assertEqual(visita.estado_autorizacion, "PRE_AUTORIZADO")
        self.assertTrue(visita.es_programada)
        pre.refresh_from_db()
        self.assertTrue(pre.utilizada)

    def test_residentes_unidad_aislado_por_condominio(self):
        self._login(self.conserje_b, self.c2)
        response = self.client.get(
            reverse("conserjeria:residentes_unidad", args=[self.unidad_a.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_rol_residente_bloqueado_en_conserjeria(self):
        self._login(self.residente_user, self.c1)
        response = self.client.get(reverse("conserjeria:visita_form"))
        self.assertEqual(response.status_code, 403)

    def test_rol_residente_bloqueado_en_unidades_admin(self):
        self._login(self.residente_user, self.c1)
        response = self.client.get(reverse("unidades:list"))
        self.assertEqual(response.status_code, 403)

    def test_preautorizaciones_endpoint_filtra_vigentes(self):
        self._login(self.conserje, self.c1)
        hoy = timezone.localdate()
        PreAutorizacion.objects.create(
            unidad=self.unidad_a, creado_por=self.residente_user,
            rut_visitante="12.345.678-5", nombre_visitante="María González",
            fecha_programada=hoy, utilizada=False,
        )
        PreAutorizacion.objects.create(
            unidad=self.unidad_a, creado_por=self.residente_user,
            rut_visitante="11.111.111-1", nombre_visitante="Usada",
            fecha_programada=hoy, utilizada=True,
        )
        PreAutorizacion.objects.create(
            unidad=self.unidad_a, creado_por=self.residente_user,
            rut_visitante="12.345.678-5", nombre_visitante="Futura",
            fecha_programada=hoy + timedelta(days=1), utilizada=False,
        )
        PreAutorizacion.objects.create(
            unidad=self.unidad_b, creado_por=self.residente_user,
            rut_visitante="12.345.678-5", nombre_visitante="Otro Condominio",
            fecha_programada=hoy, utilizada=False,
        )
        response = self.client.get(reverse("conserjeria:residentes_unidad", args=[self.unidad_a.id]))
        data = response.json()
        pre = data["pre_autorizaciones"]
        self.assertEqual(len(pre), 1)
        self.assertEqual(pre[0]["nombre_visitante"], "María González")

    def test_preautorizacion_lookup_rut_normaliza(self):
        self._login(self.conserje, self.c1)
        PreAutorizacion.objects.create(
            unidad=self.unidad_a, creado_por=self.residente_user,
            rut_visitante="12.345.678-5", nombre_visitante="María González",
            fecha_programada=timezone.localdate(), utilizada=False,
        )
        response = self.client.get(
            reverse("conserjeria:preautorizacion_lookup", args=[self.unidad_a.id]),
            {"rut": "123456785"},
        )
        data = response.json()
        self.assertTrue(data["encontrada"])
        self.assertEqual(data["rut_visitante"], "12.345.678-5")

        sin_match = self.client.get(
            reverse("conserjeria:preautorizacion_lookup", args=[self.unidad_a.id]),
            {"rut": "11.111.111-1"},
        )
        self.assertFalse(sin_match.json()["encontrada"])

    def test_preautorizacion_lookup_anti_idor(self):
        self._login(self.conserje_b, self.c2)
        response = self.client.get(
            reverse("conserjeria:preautorizacion_lookup", args=[self.unidad_a.id]),
            {"rut": "12.345.678-5"},
        )
        self.assertEqual(response.status_code, 404)

    def test_extraer_rut_desde_input(self):
        self.assertEqual(extraer_rut_desde_input("123456785"), "12.345.678-5")
        self.assertEqual(extraer_rut_desde_input("12.345.678-5"), "12.345.678-5")
        self.assertEqual(extraer_rut_desde_input("RUN=12.345.678-5"), "12.345.678-5")
        self.assertEqual(extraer_rut_desde_input("abc RUN=12345678-5 xyz"), "12.345.678-5")
        self.assertEqual(extraer_rut_desde_input("12345678-4"), "")
        self.assertEqual(extraer_rut_desde_input("basura"), "")

    def test_visitante_lookup_dentro_plazo(self):
        self._login(self.conserje, self.c1)
        Visita.objects.create(
            unidad=self.unidad_a,
            registrado_por=self.conserje,
            tipo_documento="RUT",
            rut_documento="12.345.678-5",
            nombre_visitante="María González",
            empresa_proveedora="ACME Ltda.",
            especialidad="Electricidad",
        )
        response = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "123456785"})
        data = response.json()
        self.assertTrue(data["encontrado"])
        self.assertEqual(data["rut_formateado"], "12.345.678-5")
        self.assertEqual(data["nombre_visitante"], "María González")
        self.assertEqual(data["empresa_proveedora"], "ACME Ltda.")

    def test_visitante_lookup_fuera_plazo(self):
        self._login(self.conserje, self.c1)
        visita = Visita.objects.create(
            unidad=self.unidad_a, registrado_por=self.conserje,
            rut_documento="12.345.678-5", nombre_visitante="Antiguo",
        )
        Visita.objects.filter(pk=visita.pk).update(
            fecha_ingreso=timezone.now() - relativedelta(months=13)
        )
        response = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "12.345.678-5"})
        self.assertFalse(response.json()["encontrado"])

    def test_visitante_lookup_excluye_anonimizado(self):
        self._login(self.conserje, self.c1)
        visita = Visita.objects.create(
            unidad=self.unidad_a, registrado_por=self.conserje,
            rut_documento="12.345.678-5", nombre_visitante="Anónimo",
        )
        Visita.objects.filter(pk=visita.pk).update(anonimizado=True)
        response = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "12.345.678-5"})
        self.assertFalse(response.json()["encontrado"])

    def test_visitante_lookup_anti_idor(self):
        Visita.objects.create(
            unidad=self.unidad_a, registrado_por=self.conserje,
            rut_documento="12.345.678-5", nombre_visitante="De Otro Condominio",
        )
        self._login(self.conserje_b, self.c2)
        response = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "12.345.678-5"})
        self.assertFalse(response.json()["encontrado"])

    def test_numero_box_bloqueado_rechazado(self):
        Estacionamiento.objects.create(
            condominio=self.c1, numero="V-01", bloqueado=True, motivo="mantención ascensor"
        )
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "Juan Pérez",
                "tipo_visita": "RESIDENTE",
                "numero_box": "v-01",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("mantención ascensor", response.content.decode())

    def test_box_sin_patente_rechazado(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "Fabiola O.",
                "tipo_visita": "RESIDENTE",
                "numero_box": "03",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Debes ingresar la patente del vehículo")
        self.assertFalse(Visita.objects.filter(nombre_visitante="Fabiola O.").exists())

    def test_asigna_estacionamiento_solo_con_patente(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "Fabiola O.",
                "tipo_visita": "RESIDENTE",
                "patente": "ABCD12",
            },
        )
        self.assertEqual(response.status_code, 302)
        visita = Visita.objects.get(nombre_visitante="Fabiola O.")
        estacionamiento = getattr(visita, "estacionamiento", None)
        self.assertIsNotNone(estacionamiento)
        self.assertEqual(estacionamiento.patente, "ABCD12")
        self.assertEqual(estacionamiento.numero_box, "")

    def test_mensaje_confirmacion_al_registrar(self):
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visita_form"),
            {
                "unidad": self.unidad_a.id,
                "tipo_documento": "RUT",
                "rut_documento": "12.345.678-5",
                "nombre_visitante": "Fabiola O.",
                "tipo_visita": "RESIDENTE",
                "patente": "ABCD12",
                "numero_box": "03",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Visita de Fabiola O. registrada")

    def _visita_con_patente(self, patente, condominio=None, unidad=None, dias=0, anonimizado=False):
        u = unidad or self.unidad_a
        visita = Visita.objects.create(
            unidad=u,
            registrado_por=self.conserje,
            rut_documento="12.345.678-5",
            nombre_visitante="Fabiola O.",
            tipo_visita="RESIDENTE",
            anonimizado=anonimizado,
        )
        if anonimizado:
            Visita.objects.filter(pk=visita.pk).update(
                nombre_visitante="ANONIMIZADO", rut_documento="ANONIMIZADO"
            )
        if dias:
            Visita.objects.filter(pk=visita.pk).update(
                fecha_ingreso=timezone.now() - relativedelta(months=13)
            )
        ahora = timezone.now()
        return EstacionamientoVisita.objects.create(
            visita=visita,
            condominio=condominio or self.c1,
            patente=patente,
            numero_box="03",
            hora_inicio=ahora,
            hora_limite=ahora + timedelta(hours=4),
        )

    def test_patentes_recientes_en_lookup(self):
        self._visita_con_patente("abcd12")
        self._visita_con_patente("EFGH34")
        self._visita_con_patente("antigua", dias=13)
        self._visita_con_patente("anon", anonimizado=True)
        self._login(self.conserje, self.c1)
        data = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "123456785"}).json()
        self.assertTrue(data["encontrado"])
        self.assertEqual(data["patentes"], ["EFGH34", "ABCD12"])
        self.assertEqual(data["patente_reciente"], "EFGH34")
        self.assertNotIn("ANTIGUA", data["patentes"])
        self.assertNotIn("ANON", data["patentes"])

    def test_descartar_patente_oculta_sugerencia_pero_conserva_registro(self):
        est = self._visita_con_patente("abcd12")
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visitante_descartar_patente"),
            {"rut": "123456785", "patente": "abcd12"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["descartadas"], 1)
        est.refresh_from_db()
        self.assertTrue(est.oculta_sugerencia)
        self.assertTrue(EstacionamientoVisita.objects.filter(pk=est.pk).exists())

        data = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "123456785"}).json()
        self.assertEqual(data["patentes"], [])

    def test_descartar_patente_json_y_validacion(self):
        self._visita_con_patente("abcd12")
        self._login(self.conserje, self.c1)
        response = self.client.post(
            reverse("conserjeria:visitante_descartar_patente"),
            data='{"rut": "123456785", "patente": "abcd12"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        response = self.client.post(
            reverse("conserjeria:visitante_descartar_patente"),
            data='{"rut": "", "patente": ""}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_patentes_anti_idor_y_rbac(self):
        self._visita_con_patente("abcd12", condominio=self.c2, unidad=self.unidad_b)
        self._login(self.conserje, self.c1)
        data = self.client.get(reverse("conserjeria:visitante_lookup"), {"rut": "123456785"}).json()
        self.assertEqual(data["patentes"], [])

        comite = User.objects.create_user(username="comitePatentes", password="pass12345")
        MembresiaCondominio.objects.create(user=comite, condominio=self.c1, rol="COMITE")
        url = reverse("conserjeria:visitante_descartar_patente")
        for user in (comite, self.residente_user):
            self._login(user, self.c1)
            self.assertEqual(self.client.post(url, {"rut": "123456785", "patente": "abcd12"}).status_code, 403)
