"""Tests del mantenedor de condominios de plataforma (solo superusuario)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import MembresiaCondominio
from apps.core.models import AuditLog, Condominio

User = get_user_model()


class CondominioPlatformTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="superadmin", password="pass12345", email="super@miumbral.cl"
        )
        self.admin_edificio = User.objects.create_user(username="adminEdificio", password="pass12345")
        self.conserje = User.objects.create_user(username="conserjeEdificio", password="pass12345")
        self.c1 = Condominio.objects.create(nombre="Condominio Parque Gambino", activo=True)
        self.c2 = Condominio.objects.create(nombre="Edificio Mirador Santiago", activo=False)
        MembresiaCondominio.objects.create(user=self.admin_edificio, condominio=self.c1, rol="ADMIN")
        MembresiaCondominio.objects.create(user=self.conserje, condominio=self.c1, rol="CONSERJE")

    def _login(self, user, condominio=None):
        self.client.login(username=user.username, password="pass12345")
        if condominio is not None:
            session = self.client.session
            session["condominio_id"] = condominio.id
            session.save()

    def test_superuser_accede_y_no_superuser_403(self):
        self._login(self.superuser)
        self.assertEqual(self.client.get(reverse("core:condominios_list")).status_code, 200)
        for user in (self.admin_edificio, self.conserje):
            self._login(user, self.c1)
            self.assertEqual(self.client.get(reverse("core:condominios_list")).status_code, 403)

    def test_crear_condominio_crea_membresia_admin_y_audit(self):
        self._login(self.superuser)
        response = self.client.post(
            reverse("core:condominio_create"),
            {
                "nombre": "Nueva Comunidad",
                "direccion": "Calle Nueva 123",
                "meses_retencion_datos": 12,
            },
        )
        self.assertEqual(response.status_code, 302)
        nuevo = Condominio.objects.get(nombre="Nueva Comunidad")
        membresia = MembresiaCondominio.objects.get(user=self.superuser, condominio=nuevo)
        self.assertEqual(membresia.rol, "ADMIN")
        self.assertTrue(membresia.activo)
        self.assertTrue(AuditLog.objects.filter(accion="CONDOMINIO_CREADO").exists())

    def test_nombre_duplicado_rechazado(self):
        self._login(self.superuser)
        response = self.client.post(
            reverse("core:condominio_create"),
            {"nombre": "CONDOMINIO PARQUE GAMBINO", "direccion": "", "meses_retencion_datos": 12},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Condominio.objects.filter(nombre__iexact="Condominio Parque Gambino").count(), 1)

    def test_baja_logica_bloquea_acceso_y_limpia_sesion(self):
        self._login(self.admin_edificio, self.c1)
        self.assertEqual(self.client.get(reverse("core:configuracion")).status_code, 200)

        self._login(self.superuser, self.c1)
        response = self.client.post(reverse("core:condominio_toggle_estado", args=[self.c1.pk]))
        self.assertEqual(response.status_code, 302)
        self.c1.refresh_from_db()
        self.assertFalse(self.c1.activo)
        self.assertTrue(Condominio.objects.filter(pk=self.c1.pk).exists())
        self.assertNotIn("condominio_id", self.client.session)

        # El usuario del condominio dado de baja pierde acceso inmediatamente
        self._login(self.admin_edificio, self.c1)
        self.assertEqual(self.client.get(reverse("core:configuracion")).status_code, 403)

    def test_reactivacion(self):
        self._login(self.superuser)
        response = self.client.post(reverse("core:condominio_toggle_estado", args=[self.c2.pk]))
        self.assertEqual(response.status_code, 302)
        self.c2.refresh_from_db()
        self.assertTrue(self.c2.activo)

    def test_superuser_sin_membresias_puede_login_y_selector(self):
        NuevoSuper = User.objects.create_superuser(username="super2", password="pass12345")
        response = self.client.post(
            reverse("accounts:login"), {"username": "super2", "password": "pass12345"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:select_condominio"), response.url)

        # El selector no lo devuelve al login aunque no tenga membresías
        self.client.login(username="super2", password="pass12345")
        response = self.client.get(reverse("accounts:select_condominio"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Gestionar condominios")

    def test_filtros_q_y_estado(self):
        self._login(self.superuser)
        response = self.client.get(reverse("core:condominios_list"), {"q": "Mirador"})
        self.assertContains(response, "Edificio Mirador Santiago")
        self.assertNotContains(response, "Condominio Parque Gambino")

        response = self.client.get(reverse("core:condominios_list"), {"estado": "inactivo"})
        self.assertContains(response, "Edificio Mirador Santiago")
