"""Formularios de cuentas (login único)."""

from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    """Formulario de inicio de sesión con etiquetas y estilos operativos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"autofocus": True, "placeholder": "Usuario", "class": "input-field"}
        )
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Contraseña", "class": "input-field"}
        )
