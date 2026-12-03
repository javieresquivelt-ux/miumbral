"""Validadores de dominio para el RUT chileno (Módulo 11)."""

import re

_RUT_NO_VALIDOS = re.compile(r"[^0-9kK]")


def _limpiar_rut(rut: str) -> str:
    """Elimina puntos, guiones y espacios; conserva solo dígitos y K."""
    return _RUT_NO_VALIDOS.sub("", rut or "")


def _digito_verificador(cuerpo: str) -> str:
    """Calcula el dígito verificador de un RUT chileno (Módulo 11)."""
    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador += 1
        if multiplicador > 7:
            multiplicador = 2
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def validar_rut_chileno(rut: str) -> bool:
    """Valida el formato y el dígito verificador de un RUT chileno."""
    rut = _limpiar_rut(rut)
    if len(rut) < 2 or len(rut) > 10:
        return False
    cuerpo, verificador = rut[:-1], rut[-1].upper()
    if not cuerpo.isdigit():
        return False
    if verificador not in "0123456789K":
        return False
    return _digito_verificador(cuerpo) == verificador


def formatear_rut(rut: str) -> str:
    """Formatea un RUT limpio como ``12.345.678-5``.

    Si la entrada no puede formatearse, devuelve cadena vacía.
    """
    rut = _limpiar_rut(rut)
    if len(rut) < 2:
        return ""
    cuerpo, verificador = rut[:-1], rut[-1].upper()
    if not cuerpo.isdigit():
        return ""
    cuerpo_formateado = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo_formateado}-{verificador}"


def extraer_rut_desde_input(valor: str) -> str:
    """Extrae y normaliza un RUT desde texto plano o cadena QR (``RUN=...``).

    Devuelve el RUT formateado (``12.345.678-5``) o cadena vacía si no hay
    un RUT válido.
    """
    texto = (valor or "").strip()
    if not texto:
        return ""
    match = re.search(r"(?:RUN|RUT)\s*[:=]\s*([0-9][0-9.]*-?[0-9kK])", texto, re.IGNORECASE)
    if match:
        texto = match.group(1)
    if not validar_rut_chileno(texto):
        return ""
    return formatear_rut(texto)
