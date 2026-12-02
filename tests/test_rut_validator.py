"""Tests unitarios del validador de RUT chileno (Módulo 11)."""

from django.test import SimpleTestCase

from apps.core.validators import formatear_rut, validar_rut_chileno


class ValidadorRutChilenoTests(SimpleTestCase):
    def test_rut_valido_con_puntos_y_guion(self):
        self.assertTrue(validar_rut_chileno("12.345.678-5"))

    def test_rut_valido_sin_formato(self):
        self.assertTrue(validar_rut_chileno("123456785"))

    def test_rut_valido_con_cero_como_dv(self):
        self.assertTrue(validar_rut_chileno("1.000.013-0"))

    def test_rut_valido_con_k_como_dv(self):
        self.assertTrue(validar_rut_chileno("1.000.005-K"))

    def test_rut_valido_dv_uno(self):
        self.assertTrue(validar_rut_chileno("11.111.111-1"))

    def test_rut_invalido_dv_incorrecto(self):
        self.assertFalse(validar_rut_chileno("12.345.678-4"))

    def test_rut_invalido_caracter_no_permitido(self):
        self.assertFalse(validar_rut_chileno("12.345.678-X"))

    def test_rut_vacio(self):
        self.assertFalse(validar_rut_chileno(""))

    def test_rut_demasiado_corto(self):
        self.assertFalse(validar_rut_chileno("1"))


class FormatearRutChilenoTests(SimpleTestCase):
    def test_formatea_rut_limpio(self):
        self.assertEqual(formatear_rut("123456785"), "12.345.678-5")

    def test_formatea_rut_con_formato_existente(self):
        self.assertEqual(formatear_rut("12.345.678-5"), "12.345.678-5")

    def test_formatea_rut_con_k(self):
        self.assertEqual(formatear_rut("1000005k"), "1.000.005-K")

    def test_formatea_rut_invalido_devuelve_vacio(self):
        self.assertEqual(formatear_rut("abc"), "")
