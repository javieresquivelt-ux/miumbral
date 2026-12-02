"""Tests de aislamiento multi-comunidad y control de acceso (RBAC).

En esta etapa (Hito 2.3a) se valida el mecanismo de forma unitaria:
inyección de contexto por el middleware, filtrado del queryset por el
mixín y bloqueo por rol. La validación end-to-end anti-IDOR sobre vistas
y API se consolida en los hitos 4.2 y 6.1.
"""

from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.views.generic import ListView

from apps.accounts.models import MembresiaCondominio
from apps.core.middleware import CondominioContextMiddleware
from apps.core.mixins import RoleRequiredMixin, TenantQuerySetMixin
from apps.core.models import Condominio

User = get_user_model()


# --- Helpers de prueba -------------------------------------------------------


class _MembresiaList(TenantQuerySetMixin, ListView):
    model = MembresiaCondominio


class _Base:
    def dispatch(self, request, *args, **kwargs):
        return "ok"


class _AdminOnly(RoleRequiredMixin, _Base):
    roles_permitidos = ["ADMIN"]


# --- Middleware de contexto de condominio ------------------------------------


class CondominioContextMiddlewareTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")
        self.user = User.objects.create_user(username="u1", password="x")
        self.m1 = MembresiaCondominio.objects.create(
            user=self.user, condominio=self.c1, rol="ADMIN"
        )

    def _apply(self, request):
        middleware = CondominioContextMiddleware(lambda req: "RESPONSE")
        middleware(request)
        return request

    def test_anonimo_sin_condominio(self):
        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        request.session = {}
        self._apply(request)
        self.assertIsNone(request.condominio_activo)

    def test_autenticado_sin_sesion_de_condominio(self):
        request = RequestFactory().get("/")
        request.user = self.user
        request.session = {}
        self._apply(request)
        self.assertIsNone(request.condominio_activo)

    def test_autenticado_con_membresia_invalida(self):
        request = RequestFactory().get("/")
        request.user = self.user
        request.session = {"condominio_id": self.c2.id}
        self._apply(request)
        self.assertIsNone(request.condominio_activo)

    def test_autenticado_con_membresia_valida(self):
        request = RequestFactory().get("/")
        request.user = self.user
        request.session = {"condominio_id": self.c1.id}
        self._apply(request)
        self.assertEqual(request.condominio_activo, self.c1)
        self.assertEqual(request.membresia_activa, self.m1)

    def test_membresia_inactiva_se_ignora(self):
        self.m1.activo = False
        self.m1.save(update_fields=["activo"])
        request = RequestFactory().get("/")
        request.user = self.user
        request.session = {"condominio_id": self.c1.id}
        self._apply(request)
        self.assertIsNone(request.condominio_activo)


# --- Filtrado del queryset por condominio (anti-IDOR) ------------------------


class TenantQuerySetMixinTests(TestCase):
    def setUp(self):
        self.c1 = Condominio.objects.create(nombre="Condominio A")
        self.c2 = Condominio.objects.create(nombre="Condominio B")
        u1 = User.objects.create_user(username="u1")
        u2 = User.objects.create_user(username="u2")
        self.m1 = MembresiaCondominio.objects.create(user=u1, condominio=self.c1, rol="ADMIN")
        self.m2 = MembresiaCondominio.objects.create(user=u2, condominio=self.c2, rol="CONSERJE")

    def _view(self, condominio):
        view = _MembresiaList()
        view.request = RequestFactory().get("/")
        view.request.condominio_activo = condominio
        return view

    def test_filtra_por_condominio_activo(self):
        queryset = self._view(self.c1).get_queryset()
        self.assertEqual(list(queryset), [self.m1])
        self.assertNotIn(self.m2, queryset)

    def test_sin_condominio_activo_devuelve_none(self):
        queryset = self._view(None).get_queryset()
        self.assertFalse(queryset.exists())


# --- Control de roles (RBAC) -------------------------------------------------


class RoleRequiredMixinTests(SimpleTestCase):
    def test_rol_no_permitido_lanza_403(self):
        view = _AdminOnly()
        request = SimpleNamespace(membresia_activa=SimpleNamespace(rol="CONSERJE"))
        with self.assertRaises(PermissionDenied):
            view.dispatch(request)

    def test_sin_membresia_lanza_403(self):
        view = _AdminOnly()
        request = SimpleNamespace(membresia_activa=None)
        with self.assertRaises(PermissionDenied):
            view.dispatch(request)

    def test_rol_permitido_pasa(self):
        view = _AdminOnly()
        request = SimpleNamespace(membresia_activa=SimpleNamespace(rol="ADMIN"))
        self.assertEqual(view.dispatch(request), "ok")
