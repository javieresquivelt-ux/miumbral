"""Comando completo de poblado de datos de demostración (idempotente).

Crea 2 condominios, usuarios de 4 roles (+ admin multi-comunidad), torres,
unidades, residentes, visitas (normal, técnica, vehículo en regla, próximo a
vencer y excedido) y bloqueos de estacionamiento.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import MembresiaCondominio, User
from apps.core.models import Condominio
from apps.parking.models import BloqueoEstacionamiento, EstacionamientoVisita
from apps.units.models import Residente, Torre, Unidad
from apps.visits.models import Visita

DEMO_PASSWORD = "Miumbral123!"


class Command(BaseCommand):
    help = "Puebla datos completos de demostración (idempotente)."

    def handle(self, *args, **options):
        parque, mirador = self._condominios()
        usuarios = self._usuarios(parque, mirador)
        unidades_parque = self._estructura(
            parque,
            [
                ("Torre A", [("401", Unidad.Tipo.DEPTO), ("402", Unidad.Tipo.DEPTO), ("403", Unidad.Tipo.DEPTO)]),
                ("Torre B", [("501", Unidad.Tipo.DEPTO), ("502", Unidad.Tipo.DEPTO)]),
                ("Sala de Eventos", [("SALA-1", Unidad.Tipo.SALA_EVENTOS)]),
            ],
        )
        unidades_mirador = self._estructura(
            mirador,
            [("Torre 1", [("101", Unidad.Tipo.DEPTO), ("102", Unidad.Tipo.DEPTO)])],
        )
        self._residentes(usuarios, unidades_parque, unidades_mirador)
        self._visitas(parque, mirador, unidades_parque, unidades_mirador)
        self._bloqueos(parque)

        self.stdout.write(self.style.SUCCESS("Datos completos de demostración creados (idempotente)."))

    # --- Condominios ---------------------------------------------------------

    def _condominios(self):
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
        return parque, mirador

    # --- Usuarios ------------------------------------------------------------

    def _usuarios(self, parque, mirador):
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
        usuarios = {}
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
            usuarios[username] = user
        return usuarios

    # --- Torres y unidades ---------------------------------------------------

    def _estructura(self, condominio, torres_spec):
        unidades = {}
        for torre_nombre, unidades_info in torres_spec:
            torre, _ = Torre.objects.get_or_create(condominio=condominio, nombre=torre_nombre)
            for numero, tipo in unidades_info:
                unidad, _ = Unidad.objects.get_or_create(
                    torre=torre, numero=numero, defaults={"tipo": tipo}
                )
                unidades[f"{torre_nombre}-{numero}"] = unidad
        return unidades

    # --- Residentes ----------------------------------------------------------

    def _residentes(self, usuarios, unidades_parque, unidades_mirador):
        Residente.objects.get_or_create(
            unidad=unidades_parque["Torre A-402"],
            user=usuarios["residente.parque"],
            defaults={"nombre_completo": "Juan Pérez", "telefono_principal": "912345678"},
        )
        Residente.objects.get_or_create(
            unidad=unidades_parque["Torre A-402"],
            nombre_completo="María Pérez",
            defaults={"telefono_principal": "923456789"},
        )
        Residente.objects.get_or_create(
            unidad=unidades_parque["Torre A-401"],
            nombre_completo="Carlos Rojas",
            defaults={"telefono_principal": "934567890"},
        )
        Residente.objects.get_or_create(
            unidad=unidades_mirador["Torre 1-101"],
            user=usuarios["residente.mirador"],
            defaults={"nombre_completo": "Ana Fuentes", "telefono_principal": "945678901"},
        )

    # --- Visitas y estacionamientos ------------------------------------------

    def _visitas(self, parque, mirador, unidades_parque, unidades_mirador):
        if Visita.objects.filter(unidad__torre__condominio=parque).exists():
            return

        ahora = timezone.now()

        # Peatonal normal
        Visita.objects.create(
            unidad=unidades_parque["Torre A-401"],
            rut_documento="12.345.678-5",
            nombre_visitante="Visitante Normal",
            tipo_visita=Visita.TipoVisita.RESIDENTE,
            estado_autorizacion=Visita.EstadoAutorizacion.AUTORIZADO_LLAMADA,
            autorizado_por_nombre="Carlos Rojas",
        )

        # Técnica
        Visita.objects.create(
            unidad=unidades_parque["Torre B-501"],
            rut_documento="11.111.111-1",
            nombre_visitante="Técnico Electricista",
            tipo_visita=Visita.TipoVisita.TECNICA,
            empresa_proveedora="Servicios Eléctricos Ltda.",
            especialidad="Electricidad",
            estado_autorizacion=Visita.EstadoAutorizacion.PENDIENTE,
        )

        # Vehículo en regla
        self._vehiculo(
            unidades_parque["Torre A-402"], "ABCD12", "Vehículo En Regla",
            "12.345.678-5", hora_limite=ahora + timedelta(hours=2),
        )
        # Vehículo próximo a vencer
        self._vehiculo(
            unidades_parque["Torre A-403"], "KLMN34", "Vehículo Por Vencer",
            "9.876.543-2", hora_limite=ahora + timedelta(minutes=20),
        )
        # Vehículo excedido
        self._vehiculo(
            unidades_parque["Torre B-502"], "PQRS56", "Vehículo Excedido",
            "7.654.321-6", hora_limite=ahora - timedelta(hours=1), excedido=True,
        )

        # Mirador: una visita normal
        Visita.objects.create(
            unidad=unidades_mirador["Torre 1-101"],
            rut_documento="12.345.678-5",
            nombre_visitante="Visita Mirador",
            tipo_visita=Visita.TipoVisita.RESIDENTE,
            estado_autorizacion=Visita.EstadoAutorizacion.AUTORIZADO_LLAMADA,
        )

    def _vehiculo(self, unidad, patente, nombre, rut, hora_limite, excedido=False):
        visita = Visita.objects.create(
            unidad=unidad,
            rut_documento=rut,
            nombre_visitante=nombre,
            tipo_visita=Visita.TipoVisita.RESIDENTE,
            estado_autorizacion=Visita.EstadoAutorizacion.AUTORIZADO_LLAMADA,
        )
        EstacionamientoVisita.objects.create(
            visita=visita,
            condominio=unidad.condominio,
            patente=patente,
            numero_box="V-01",
            hora_inicio=hora_limite - timedelta(hours=2),
            hora_limite=hora_limite,
            tiempo_excedido=excedido,
        )

    # --- Bloqueos ------------------------------------------------------------

    def _bloqueos(self, parque):
        BloqueoEstacionamiento.objects.get_or_create(
            condominio=parque,
            motivo="Mantención de ascensores",
            activo=True,
            defaults={"cantidad_bloqueada": 1},
        )
