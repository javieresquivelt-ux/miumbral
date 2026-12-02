"""Formularios de cuentas (login único)."""

from django.contrib.auth.forms import AuthenticationForm

INPUT_CLASSES = (
    "w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm "
    "text-slate-900 placeholder-slate-400 shadow-sm transition focus:border-sky-500 "
    "focus:ring-2 focus:ring-sky-500/25 focus:outline-none dark:border-slate-600 "
    "dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-500 "
    "dark:focus:border-emerald-500 dark:focus:ring-emerald-500/25"
)


class LoginForm(AuthenticationForm):
    """Formulario de inicio de sesión con etiquetas y estilos operativos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"autofocus": True, "placeholder": "Usuario", "class": INPUT_CLASSES}
        )
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Contraseña", "class": INPUT_CLASSES}
        )
