"""Middleware de contexto de condominio activo (multi-tenant).

Inyecta en cada request autenticado `request.condominio_activo` y
`request.membresia_activa` según la membresía seleccionada en la sesión,
o `None` si no hay contexto válido.
"""

from apps.accounts.models import MembresiaCondominio


class CondominioContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.condominio_activo = None
        request.membresia_activa = None

        if request.user.is_authenticated:
            condominio_id = request.session.get("condominio_id")
            if condominio_id is not None:
                membresia = (
                    MembresiaCondominio.objects.filter(
                        user=request.user,
                        condominio_id=condominio_id,
                        activo=True,
                    )
                    .select_related("condominio")
                    .first()
                )
                if membresia is not None:
                    request.condominio_activo = membresia.condominio
                    request.membresia_activa = membresia

        return self.get_response(request)
