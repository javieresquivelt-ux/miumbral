"""Comando base de poblado de datos de demostración (idempotente).

Crea 2 condominios y usuarios de prueba para los 4 roles (más un
administrador multi-comunidad). La versión completa (torres, unidades,
residentes y visitas) se amplía en el Hito 5.
"""

from django.core.management.base import BaseCommand

from apps.accounts.models import MembresiaCondominio, User
from apps.core.models import Condominio

DEMO_PASSWORD = "Miumbral123!"


class Command(BaseCommand):
    help = "Puebla datos base de demostración (2 condominios + usuarios de 4 roles)."

    def handle(self, *args, **options):
        parque, _ = Condominio.objects.get_or_create(
            nombre="Condominio Parque Gambino",
            defaults={
                "direccion": "Av. Parque Gambino 123, Santiago",
                "capacidad_estacionamientos_total": 10,
                "meses_retencion_datos": 12,
            },
        )
        mirador, _ = Condominio.objects.get_or_create(
            nombre="Edificio Mirador Santiago",
            defaults={
                "direccion": "Calle Mirador 456, Santiago",
                "capacidad_estacionamientos_total": 8,
                "meses_retencion_datos": 12,
            },
        )

        plan = [
            # (username, first_name, last_name, rol, [condominios], es_admin)
            ("admin", "Admin", "MiUmbral", MembresiaCondominio.Rol.ADMIN, [parque, mirador], True),
            ("conserje.parque", "Conserje", "Parque", MembresiaCondominio.Rol.CONSERJE, [parque], False),
            ("comite.parque", "Comité", "Parque", MembresiaCondominio.Rol.COMITE, [parque], False),
            ("residente.parque", "Residente", "Parque", MembresiaCondominio.Rol.RESIDENTE, [parque], False),
            ("conserje.mirador", "Conserje", "Mirador", MembresiaCondominio.Rol.CONSERJE, [mirador], False),
            ("comite.mirador", "Comité", "Mirador", MembresiaCondominio.Rol.COMITE, [mirador], False),
            ("residente.mirador", "Residente", "Mirador", MembresiaCondominio.Rol.RESIDENTE, [mirador], False),
        ]

        for username, first_name, last_name, rol, condominios, es_admin in plan:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@miumbral.cl",
                    "is_staff": es_admin,
                    "is_superuser": es_admin,
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])
            for condominio in condominios:
                MembresiaCondominio.objects.get_or_create(
                    user=user,
                    condominio=condominio,
                    defaults={"rol": rol, "activo": True},
                )

        self.stdout.write(self.style.SUCCESS("Datos base de demostración creados (idempotente)."))
