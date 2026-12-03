"""Tests del alta opcional de cuenta de acceso al Portal desde ResidenteForm."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import MembresiaCondominio
from apps.core.models import AuditLog, Condominio
from apps.units.models import Residente, Torre, Unidad

User = get_user_model()


class ResidentePortalAccountTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")

        self.admin = User.objects.create_user(username="adminA", password="pass12345")
        MembresiaCondominio.objects.create(user=self.admin, condominio=self.c1, rol="ADMIN")

        torre = Torre.objects.create(condominio=self.c1, nombre="Torre A")
        self.unidad = Unidad.objects.create(torre=torre, numero="402")

    def _login(self):
        self.client.login(username="adminA", password="pass12345")
        session = self.client.session
        session["condominio_id"] = self.c1.id
        session.save()

    def _datos(self, **overrides):
        data = {
            "unidad": self.unidad.id,
            "nombre_completo": "Juan Pérez",
            "telefono_principal": "912345678",
            "telefono_secundario": "",
            "activo": "on",
        }
        data.update(overrides)
        return data

    def test_crear_sin_acceso_portal_no_crea_usuario(self):
        self._login()
        usuarios_antes = User.objects.count()
        response = self.client.post(reverse("unidades:residente_create"), self._datos())
        self.assertEqual(response.status_code, 302)
        residente = Residente.objects.get(nombre_completo="Juan Pérez")
        self.assertIsNone(residente.user)
        self.assertEqual(User.objects.count(), usuarios_antes)

    def test_crear_con_acceso_portal(self):
        self._login()
        response = self.client.post(
            reverse("unidades:residente_create"),
            self._datos(
                crear_acceso_portal="on",
                nuevo_username="portal.juan",
                nuevo_email="juan@example.com",
                nueva_password="clave12345",
            ),
        )
        self.assertEqual(response.status_code, 302)

        usuario = User.objects.get(username="portal.juan")
        self.assertEqual(usuario.first_name, "Juan")
        self.assertEqual(usuario.last_name, "Pérez")

        membresia = MembresiaCondominio.objects.get(user=usuario, condominio=self.c1)
        self.assertEqual(membresia.rol, "RESIDENTE")
        self.assertTrue(membresia.activo)

        residente = Residente.objects.get(nombre_completo="Juan Pérez")
        self.assertEqual(residente.user, usuario)

        self.assertTrue(
            AuditLog.objects.filter(accion="USUARIO_MEMBRESIA_CREADA").exists()
        )

    def test_username_existente_rechazado(self):
        self._login()
        User.objects.create_user(username="portal.juan", password="x")
        response = self.client.post(
            reverse("unidades:residente_create"),
            self._datos(
                crear_acceso_portal="on",
                nuevo_username="portal.juan",
                nueva_password="clave12345",
            ),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Residente.objects.filter(nombre_completo="Juan Pérez").exists())

    def test_faltan_datos_requeridos_rechazado(self):
        self._login()
        response = self.client.post(
            reverse("unidades:residente_create"),
            self._datos(crear_acceso_portal="on", nuevo_username="portal.juan"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Residente.objects.filter(nombre_completo="Juan Pérez").exists())
        self.assertFalse(User.objects.filter(username="portal.juan").exists())

    def test_eliminar_unico_residente_desactiva_membresia(self):
        usuario = User.objects.create_user(username="res.portal", password="x")
        MembresiaCondominio.objects.create(user=usuario, condominio=self.c1, rol="RESIDENTE", activo=True)
        residente = Residente.objects.create(
            unidad=self.unidad,
            user=usuario,
            nombre_completo="Ana Fuentes",
            telefono_principal="912345678",
        )
        self._login()
        response = self.client.post(reverse("unidades:residente_delete", args=[residente.id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Residente.objects.filter(pk=residente.id).exists())
        membresia = MembresiaCondominio.objects.get(user=usuario, condominio=self.c1)
        self.assertFalse(membresia.activo)
        self.assertTrue(User.objects.filter(pk=usuario.id).exists())

    def test_eliminar_residente_con_otro_departamento_mantiene_membresia(self):
        usuario = User.objects.create_user(username="res.portal2", password="x")
        MembresiaCondominio.objects.create(user=usuario, condominio=self.c1, rol="RESIDENTE", activo=True)
        unidad2 = Unidad.objects.create(torre=self.unidad.torre, numero="403")
        r1 = Residente.objects.create(
            unidad=self.unidad, user=usuario, nombre_completo="Ana Fuentes", telefono_principal="9"
        )
        Residente.objects.create(
            unidad=unidad2, user=usuario, nombre_completo="Ana Fuentes", telefono_principal="9"
        )
        self._login()
        response = self.client.post(reverse("unidades:residente_delete", args=[r1.id]))
        self.assertEqual(response.status_code, 302)
        membresia = MembresiaCondominio.objects.get(user=usuario, condominio=self.c1)
        self.assertTrue(membresia.activo)

    def test_crear_acceso_portal_initial_segun_operacion(self):
        from apps.units.forms import ResidenteForm

        crear = ResidenteForm(condominio=self.c1)
        self.assertTrue(crear.fields["crear_acceso_portal"].initial)

        residente = Residente.objects.create(
            unidad=self.unidad, nombre_completo="Ana Fuentes", telefono_principal="9"
        )
        editar = ResidenteForm(instance=residente, condominio=self.c1)
        self.assertFalse(editar.fields["crear_acceso_portal"].initial)
