"""Tests del mantenedor de usuarios y roles por condominio."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import MembresiaCondominio
from apps.core.models import Condominio

User = get_user_model()


class AccountsManagementTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")

        self.admin_a = User.objects.create_user(username="adminA", password="pass12345")
        self.admin_b = User.objects.create_user(username="adminB", password="pass12345")
        self.conserje_a = User.objects.create_user(username="conserjeA", password="pass12345")
        self.residente_a = User.objects.create_user(username="residenteA", password="pass12345")

        self.m_admin_a = MembresiaCondominio.objects.create(user=self.admin_a, condominio=self.c1, rol="ADMIN")
        self.m_admin_b = MembresiaCondominio.objects.create(user=self.admin_b, condominio=self.c2, rol="ADMIN")
        self.m_conserje_a = MembresiaCondominio.objects.create(user=self.conserje_a, condominio=self.c1, rol="CONSERJE")
        self.m_residente_a = MembresiaCondominio.objects.create(user=self.residente_a, condominio=self.c1, rol="RESIDENTE")

    def _login(self, user, condominio):
        self.client.login(username=user.username, password="pass12345")
        session = self.client.session
        session["condominio_id"] = condominio.id
        session.save()

    def test_listado_aislado_por_condominio(self):
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuarios"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("adminA", content)
        self.assertIn("conserjeA", content)
        self.assertIn("residenteA", content)
        self.assertNotIn("adminB", content)

    def test_rol_no_admin_bloqueado(self):
        self._login(self.conserje_a, self.c1)
        response = self.client.get(reverse("core:usuarios"))
        self.assertEqual(response.status_code, 403)

    def test_crear_usuario_nuevo_con_rol(self):
        self._login(self.admin_a, self.c1)
        response = self.client.post(
            reverse("core:usuario_create"),
            {
                "username": "nuevo1",
                "first_name": "Nuevo",
                "last_name": "Usuario",
                "email": "nuevo1@example.com",
                "password": "clave12345",
                "rol": "CONSERJE",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="nuevo1")
        membresia = MembresiaCondominio.objects.get(user=user, condominio=self.c1)
        self.assertEqual(membresia.rol, "CONSERJE")
        self.assertTrue(membresia.activo)

    def test_vincular_usuario_existente(self):
        existente = User.objects.create_user(username="existente", password="x")
        self._login(self.admin_a, self.c1)
        response = self.client.post(
            reverse("core:usuario_create"),
            {"username": "existente", "email": "", "password": "", "rol": "COMITE"},
        )
        self.assertEqual(response.status_code, 302)
        membresia = MembresiaCondominio.objects.get(user=existente, condominio=self.c1)
        self.assertEqual(membresia.rol, "COMITE")

    def test_editar_rol(self):
        self._login(self.admin_a, self.c1)
        response = self.client.post(
            reverse("core:usuario_edit", args=[self.m_conserje_a.id]),
            {"rol": "COMITE", "activo": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.m_conserje_a.refresh_from_db()
        self.assertEqual(self.m_conserje_a.rol, "COMITE")

    def test_admin_no_puede_desactivarse_a_si_mismo(self):
        self._login(self.admin_a, self.c1)
        response = self.client.post(
            reverse("core:usuario_edit", args=[self.m_admin_a.id]),
            {"rol": "ADMIN"},
        )
        self.assertEqual(response.status_code, 200)
        self.m_admin_a.refresh_from_db()
        self.assertTrue(self.m_admin_a.activo)
        self.assertEqual(self.m_admin_a.rol, "ADMIN")

    def test_admin_no_puede_quitarse_su_rol_admin(self):
        self._login(self.admin_a, self.c1)
        response = self.client.post(
            reverse("core:usuario_edit", args=[self.m_admin_a.id]),
            {"rol": "CONSERJE", "activo": "on"},
        )
        self.assertEqual(response.status_code, 200)
        self.m_admin_a.refresh_from_db()
        self.assertEqual(self.m_admin_a.rol, "ADMIN")

    def test_editar_membresia_otro_condominio_404(self):
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuario_edit", args=[self.m_admin_b.id]))
        self.assertEqual(response.status_code, 404)

    def test_busqueda_por_username(self):
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuarios"), {"q": "conserjeA"})
        content = response.content.decode()
        self.assertIn("conserjeA", content)
        self.assertNotIn("residenteA", content)
        self.assertNotIn("adminB", content)

    def test_busqueda_por_correo(self):
        self.admin_a.email = "admin@correo.cl"
        self.admin_a.save(update_fields=["email"])
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuarios"), {"q": "admin@correo.cl"})
        content = response.content.decode()
        self.assertIn("adminA", content)
        self.assertNotIn("residenteA", content)

    def test_filtro_por_rol(self):
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuarios"), {"rol": "CONSERJE"})
        content = response.content.decode()
        self.assertIn("conserjeA", content)
        self.assertNotIn("residenteA", content)
        self.assertNotIn("adminA", content)

    def test_filtro_por_estado(self):
        self.m_residente_a.activo = False
        self.m_residente_a.save(update_fields=["activo"])
        self._login(self.admin_a, self.c1)

        response = self.client.get(reverse("core:usuarios"), {"estado": "inactivo"})
        content = response.content.decode()
        self.assertIn("residenteA", content)
        self.assertNotIn("adminA", content)

        response = self.client.get(reverse("core:usuarios"), {"estado": "activo"})
        content = response.content.decode()
        self.assertIn("adminA", content)
        self.assertNotIn("residenteA", content)

    def test_combinacion_filtros_mantiene_aislamiento(self):
        self._login(self.admin_a, self.c1)
        response = self.client.get(reverse("core:usuarios"), {"q": "conserje", "rol": "CONSERJE"})
        content = response.content.decode()
        self.assertIn("conserjeA", content)
        self.assertNotIn("adminB", content)
        self.assertNotIn("adminA", content)
