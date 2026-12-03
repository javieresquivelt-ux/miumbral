# Especificaciones Técnicas — MiUmbral (`miumbral.cl`)

> **Proyecto:** Plataforma Web Multi-Comunidad para Control de Acceso y Estacionamientos de Visita  
> **Caso Piloto (MVP):** Condominio Parque Gambino, Santiago de Chile  
> **Objetivo Comercial:** Producto SaaS real comercializable (`miumbral.cl`) para comunidades residenciales en Chile  
> **Objetivo Académico:** Proyecto Final de Máster (PFM) — Máster en Desarrollo Full Stack (Conquer Blocks)  
> **Marco Normativo:** Ley N° 21.442 de Copropiedad Inmobiliaria (Chile)  
> **Metodología:** HARNESS (`ANALIZAR → PLANIFICAR → APROBAR → EJECUTAR → REGISTRAR → APRENDER`)  
> **Flujo Multi-Modelo IA:** Planificador (`Antigravity / Gemini 4`) → Ejecutor (`OpenCode / DeepSeek`)

---

## 1. Visión General y Doble Propósito Esencial

**MiUmbral** nace con un **doble propósito esencial e indivisible**:
1. **Solución Real y Comercializable:** Digitaliza el control de acceso peatonal, técnico y vehicular en conserjerías de condominios chilenos (piloto: **Condominio Parque Gambino**), reemplazando el cuaderno físico por un SaaS **multi-comunidad con aislamiento lógico (`condominio_id`)** accesible desde una URL única (`miumbral.cl/login/`), listo para ser operado y comercializado a múltiples comunidades.
2. **Entregable Final Académico (PFM — Conquer Blocks):** Cumple estrictamente todos los requisitos de la rúbrica del Máster (backend sólido en Django 5, API REST propia con DRF, consola interactiva en React consumiendo datos reales en URL pública HTTPS, tests automatizados, historial limpio de commits y trazabilidad documental completa para la Memoria PDF y la defensa oral).

### Objetivos Clave
1. **Operación Keyboard-First en Conserjería:** Registro ágil de visitas, validación matemática de RUT chileno (Módulo 11) y validación cruzada telefónica con residentes.
2. **Control en Tiempo Real de Estacionamientos de Visita (Límite 4 Horas):** Consola interactiva en **React 18+ (Vite)** conectada a API REST propia en **Django REST Framework (DRF)** con temporizador regresivo en vivo, alertas visuales (verde/amarillo/rojo parpadeante), bloqueo por falta de cupos y gestión de cupos en mantención.
3. **Aislamiento Multi-Comunidad (RBAC):** 4 roles diferenciados (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`) asociados mediante `MembresiaCondominio`, con `CondominioContextMiddleware` y `TenantQuerySetMixin` que impiden acceso cruzado (IDOR) entre condominios.
4. **Cumplimiento Ley N° 21.442 y Rúbrica PFM:** Bitácora inmutable (`AuditLog`), purga/anonimización automática de datos personales (`purge_expired_visits`), despliegue HTTPS en Docker Compose, tests automatizados y trazabilidad documental en `memory.md`.

---

## 2. Stack Tecnológico (Estricto)

| Capa | Tecnología | Justificación y Alcance |
| :--- | :--- | :--- |
| **Backend Core** | Python 3.12+ / Django 5.x | Arquitectura monolítica modular, ORM, Auth, CSRF, Templates. |
| **API REST** | Django REST Framework (DRF) | Endpoints `/api/v1/` protegidos por SessionAuth + CSRF + contexto de condominio. |
| **Frontend Core** | Django Templates + Tailwind CSS | Vistas de Auth, selector de comunidad, mantenedores, auditoría y portal residente. Incluye switch Claro/Oscuro (`localStorage`). |
| **Frontend Interactivo** | React 18+ (Vite) | Montado en la consola operativa de Conserjería (`/conserjeria/consola/`) consumiendo datos reales de DRF. |
| **Base de Datos** | PostgreSQL 16+ | Aislamiento lógico por `condominio_id`, índices compuestos y restricciones de integridad. |
| **Tareas Programadas** | Django Management Commands + `cron` | `purge_expired_visits` (anonimización Ley 21.442) y `seed_demo_data`. |
| **Contenedores y Proxy** | Docker, Docker Compose, Gunicorn, Nginx | Despliegue reproducible en Ubuntu 26.04.1 LTS (dev) y VPS Hostinger (`cystec.cloud` / `miumbral.cl`) con SSL. |

> **Restricción de Stack:** No incorporar HTMX, Alpine.js, Celery ni Redis.

---

## 3. Arquitectura de Directorios

```text
miumbral/
├── .env.example                    # Plantilla de variables de entorno (sin secretos)
├── .gitignore                      # Exclusiones Git (.env, __pycache__, node_modules, dist, etc.)
├── README.md                       # Documentación pública del repositorio (PFM)
├── spec.md                         # Especificaciones técnicas (este documento)
├── agent.md                        # Reglas de operación HARNESS para agentes IA
├── task.md                         # Plan maestro atómico por hitos
├── memory.md                       # Bitácora de decisiones, errores resueltos y uso de IA
├── manage.py
├── requirements.txt                # Dependencias Python pineadas con versión exacta
├── Dockerfile
├── docker-compose.yml
├── especificaciones/               # Documentos de entrada originales
├── config/                         # Configuración central de Django
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/                       # Mixins multi-tenant, middleware, validadores RUT, AuditLog, management commands
│   │   ├── admin.py                # Registro en /admin/ de Condominio y AuditLog (solo lectura)
│   │   ├── middleware.py           # CondominioContextMiddleware
│   │   ├── mixins.py               # TenantQuerySetMixin, RoleRequiredMixin
│   │   ├── permissions.py          # Permisos DRF por rol (IsConserje, IsOperativoRead)
│   │   ├── validators.py           # validar_rut_chileno (Módulo 11), formatear_rut, extraer_rut_desde_input
│   │   ├── models.py               # Condominio, AuditLog
│   │   ├── forms.py                # CondominioConfigForm
│   │   ├── services.py             # registrar_audit_log()
│   │   ├── management/commands/
│   │   │   ├── seed_demo_data.py
│   │   │   └── purge_expired_visits.py
│   │   └── views.py                # Healthcheck, dashboard redirector, comité y configuración admin
│   ├── accounts/                   # User, MembresiaCondominio, login único, selector y gestión de membresías
│   │   ├── admin.py                # Registro de User (UserAdmin) y MembresiaCondominio
│   │   ├── models.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── units/                      # Torre, Unidad, Residente (mantenedores + portal residente)
│   │   ├── models.py
│   │   ├── forms.py
│   │   ├── views.py                # CRUD admin (con tenant_lookup por nivel)
│   │   ├── portal_views.py         # Portal de residente (rol RESIDENTE)
│   │   ├── urls.py
│   │   └── urls_portal.py
│   ├── visits/                     # Visita, PreAutorizacion, Libro de Visitas, API DRF /api/v1/visits/
│   │   ├── models.py
│   │   ├── forms.py
│   │   ├── serializers.py
│   │   ├── api_views.py
│   │   ├── services.py             # preautorizacion_vigente(), visitante_reciente()
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── api_urls.py
│   └── parking/                    # Estacionamiento (mantenedor), EstacionamientoVisita, Bloqueo, API DRF /api/v1/parking/
│       ├── admin.py                # Registro de los 3 modelos de parking en /admin/
│       ├── models.py               # Estacionamiento, EstacionamientoVisita, BloqueoEstacionamiento
│       ├── forms.py                # EstacionamientoForm (motivo obligatorio si bloqueado)
│       ├── serializers.py
│       ├── api_views.py
│       ├── views.py                # CRUD de estacionamientos (solo ADMIN)
│       ├── services.py             # Capacidad operativa (bloqueos aditivos), libres, validación de cupo
│       └── urls.py                 # Mantenedor ADMIN + API DRF
├── frontend/                       # Aplicación React + Vite (Consola Estacionamientos 4h + Visitas Activas)
│   ├── package.json
│   ├── vite.config.js              # Build hacia static/frontend/ con manifest o nombre fijo
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api/client.js           # Fetch wrapper con X-CSRFToken desde cookie/meta
│       ├── components/
│       │   ├── ParkingStatsHeader.jsx
│       │   ├── ActiveVisitsTable.jsx
│       │   ├── CountdownBadge.jsx
│       │   └── MaintenanceModal.jsx
│       └── utils/time.js
├── templates/                      # Django Templates + Tailwind CSS
│   ├── base.html                   # Navbar responsive, selector condominio, toggle Sol/Luna, atajos, mensajes
│   ├── includes/
│   │   └── field_errors.html       # Bloque reutilizable de errores de campo (icono + role=alert)
│   ├── accounts/
│   │   ├── login.html              # Split-screen SaaS (panel brand + tarjeta de acceso)
│   │   └── select_condominio.html
│   ├── conserjeria/
│   │   ├── consola.html            # Monta <div id="react-parking-console"></div> + bundle Vite
│   │   └── visita_form.html        # Registro keyboard-first + residentes, pre-autorización y visitante frecuente en vivo
│   ├── units/
│   │   ├── unidades_list.html
│   │   ├── object_form.html        # Formulario genérico de CRUD (con alta opcional de cuenta Portal)
│   │   ├── object_confirm_delete.html
│   │   └── residente_portal.html
│   └── admin_edificio/
│       ├── configuracion.html      # Parámetros condominio + accesos rápidos
│       ├── actividad_visitas.html  # Trazabilidad de visitas/excesos + bitácora (ADMIN y COMITE)
│       ├── usuarios_list.html      # Búsqueda + filtros por rol/estado + columna Unidad
│       ├── usuario_form.html       # Alta/edición de membresías del equipo operativo
│       ├── residente_acceso_form.html # Habilitar/editar acceso de residentes
│       ├── estacionamientos_list.html # Mantenedor de espacios (tabla overflow-x-auto)
│       ├── estacionamiento_form.html
│       └── estacionamiento_confirm_delete.html
│   └── plataforma/
│       ├── condominios_list.html    # Mantenedor SaaS de condominios (solo superusuario)
│       └── condominio_form.html
├── static/
│   ├── css/                        # Tailwind compilado / estilos base
│   ├── img/                        # logo-mark.svg (isotipo) y logo-brand.jpg (arte)
│   ├── js/                         # keyboard-shortcuts.js, mobile-menu.js, theme-toggle.js
│   └── frontend/                   # Output compilado de Vite (CSS + JS)
├── docker/
│   ├── entrypoint.sh               # migrate + collectstatic al arrancar el contenedor
│   └── nginx/
│       └── default.conf            # Reverse proxy HTTPS + static files + headers de seguridad
├── docker-compose.override.yml     # Overrides SOLO desarrollo (expone db en 5434)
└── tests/                          # Suite de tests unitarios e integración
    ├── test_rut_validator.py
    ├── test_tenant_isolation.py    # Pruebas críticas anti-IDOR entre condominios
    ├── test_parking_api.py
    ├── test_parking_management.py  # CRUD ADMIN, motivo, capacidad y anti-IDOR
    ├── test_visits_flow.py
    ├── test_accounts_management.py # Usuarios/roles, filtros y vinculación Residente↔Usuario
    ├── test_residente_account.py   # Alta de cuenta Portal desde ResidenteForm
    ├── test_condominio_platform.py # Mantenedor SaaS (superusuario), baja lógica y sesión
    └── test_purge_command.py
```

---

## 4. Modelo de Datos y Diagrama ERD

```mermaid
erDiagram
    CONDOMINIO ||--|{ MEMBRESIA_CONDOMINIO : agrupa
    USER ||--|{ MEMBRESIA_CONDOMINIO : pertenece
    CONDOMINIO ||--|{ TORRE : contiene
    CONDOMINIO ||--o{ ESTACIONAMIENTO : contiene
    CONDOMINIO ||--o{ BLOQUEO_ESTACIONAMIENTO : configura
    CONDOMINIO ||--o{ AUDIT_LOG : registra
    USER ||--o{ AUDIT_LOG : ejecuta
    USER ||--o{ RESIDENTE : vincula
    TORRE ||--|{ UNIDAD : tiene
    UNIDAD ||--|{ RESIDENTE : habita
    UNIDAD ||--o{ PRE_AUTORIZACION : genera
    UNIDAD ||--o{ VISITA : recibe
    VISITA ||--o| ESTACIONAMIENTO_VISITA : ocupa
```

### Definición de Modelos Principales
1. **`Condominio`** (`apps.core.models`):
    - `nombre` (CharField 150), `direccion` (CharField 255), `capacidad_estacionamientos_total` (PositiveIntegerField, default=10; solo fallback histórico, **no se expone en el formulario de configuración**), `meses_retencion_datos` (PositiveIntegerField, default=12), `activo` (BooleanField, default=True).
2. **`User`** (`apps.accounts.models`, hereda de `AbstractUser`):
   - Campos estándar Django (`username`, `email`, `first_name`, `last_name`, `password`).
3. **`MembresiaCondominio`** (`apps.accounts.models`):
   - `user` (FK), `condominio` (FK), `rol` (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`), `activo` (bool).
   - `UniqueConstraint(fields=['user', 'condominio'])`.
4. **`Torre`** (`apps.units.models`):
   - `condominio` (FK), `nombre` (CharField 50). `UniqueConstraint(fields=['condominio', 'nombre'])`.
5. **`Unidad`** (`apps.units.models`):
   - `torre` (FK), `numero` (CharField 20), `tipo` (`DEPTO`, `CASA`, `SALA_EVENTOS`). `UniqueConstraint(fields=['torre', 'numero'])`.
6. **`Residente`** (`apps.units.models`):
   - `unidad` (FK), `user` (FK nullable), `nombre_completo` (CharField 150), `telefono_principal` (CharField 20), `telefono_secundario` (CharField 20, blank=True), `activo` (bool, default=True).
7. **`Visita`** (`apps.visits.models`):
   - `unidad` (FK), `registrado_por` (FK User, `SET_NULL`, null=True), `tipo_documento` (`RUT`, `PASAPORTE`, `QR_CI_CHILE`, default=`RUT`), `rut_documento` (CharField 20), `nombre_visitante` (CharField 150), `tipo_visita` (`RESIDENTE`, `SALA_EVENTOS`, `TECNICA`), `empresa_proveedora` (CharField 120, blank=True), `especialidad` (CharField 100, blank=True), `es_programada` (bool, default=False), `estado_autorizacion` (`PENDIENTE`, `AUTORIZADO_LLAMADA`, `PRE_AUTORIZADO`, `RECHAZADO`), `autorizado_por_nombre` (CharField 150, blank=True), `fecha_ingreso` (DateTimeField, auto_now_add=True), `fecha_salida` (DateTimeField, null=True, blank=True), `anonimizado` (bool, default=False).
   - Índices en `(fecha_salida)`, `(unidad, fecha_ingreso)` y `(rut_documento, fecha_ingreso)` (soporta el autocompletado de visitantes frecuentes).
8. **`Estacionamiento`** (`apps.parking.models`):
   - `condominio` (FK), `numero` (CharField 20), `ubicacion` (CharField 120, blank=True), `bloqueado` (bool, default=False), `motivo` (CharField 255, blank=True, obligatorio en el form si `bloqueado=True` y limpiado si no).
   - `UniqueConstraint(fields=['condominio', 'numero'])`; `verbose_name="Espacio de estacionamiento"`.
   - Bloqueo **estructural** de mantenedor ADMIN: descuenta 1 cupo por espacio en `capacidad_operativa`.
9. **`EstacionamientoVisita`** (`apps.parking.models`):
   - `visita` (OneToOneField `Visita`), `condominio` (FK `Condominio`), `patente` (CharField 12), `numero_box` (CharField 15, blank=True), `hora_inicio` (DateTimeField), `hora_limite` (DateTimeField = `hora_inicio + 4h`), `tiempo_excedido` (bool, default=False).
   - Índice en `(condominio, hora_limite)`.
9. **`BloqueoEstacionamiento`** (`apps.parking.models`):
   - `condominio` (FK), `cantidad_bloqueada` (PositiveIntegerField), `motivo` (CharField 255), `activo` (bool, default=True), `creado_por` (FK User, `SET_NULL`, null=True), `created_at` (DateTimeField, auto_now_add=True).
   - Bloqueo **temporal** de conserjería: descuenta la suma de `cantidad_bloqueada` de los bloqueos activos.
10. **`PreAutorizacion`** (`apps.visits.models`):
    - `unidad` (FK), `creado_por` (FK User), `rut_visitante` (CharField 20), `nombre_visitante` (CharField 150), `fecha_programada` (DateField), `utilizada` (bool, default=False), `created_at` (DateTimeField, auto_now_add=True).
11. **`AuditLog`** (`apps.core.models`):
    - `condominio` (FK), `usuario` (FK User, `SET_NULL`, null=True), `accion` (CharField 80), `detalle` (TextField), `timestamp` (DateTimeField, auto_now_add=True).

---

## 5. Aislamiento Multi-Comunidad y Seguridad

1. **`CondominioContextMiddleware`:**
   - En cada request autenticado, lee `request.session.get('condominio_id')`.
   - Valida que exista una `MembresiaCondominio` activa para `(request.user, condominio_id)` **y** con `condominio__activo=True`.
   - Inyecta `request.condominio_activo` y `request.membresia_activa` (o `None` si no hay contexto válido) y limpia `session['condominio_id']`/`rol` si la membresía o el condominio dejan de ser válidos.
2. **`TenantQuerySetMixin`:**
   - Mixin reutilizable para vistas Django (CBV) y ViewSets/APIViews de DRF.
   - Define `tenant_lookup = 'condominio'` (sobreescribible, ej. `'torre__condominio'` o `'unidad__torre__condominio'`).
   - En `get_queryset()`, fuerza `.filter(**{self.tenant_lookup: self.request.condominio_activo})`. Si `condominio_activo` es `None`, retorna `.none()` o responde `403`.
3. **Control de Roles (`RoleRequiredMixin` / DRF Permissions):**
    - `ADMIN`: Configuración de condominio, usuarios/membresías (equipo + acceso de residentes), unidades/residentes, **mantenedor de estacionamientos**, reportes.
   - `CONSERJE`: Consola operativa, registro/salida de visitas, bloqueos de estacionamiento.
   - `COMITE`: Solo lectura (`GET` / vistas de consulta) en métricas, excesos y `AuditLog`.
    - `RESIDENTE`: Solo su propia `Unidad` (`unidad__residentes__user=request.user`): teléfonos, pre-autorizaciones e historial de su departamento.
4. **Mantenedor de plataforma (`SuperuserRequiredMixin`):** los condominios de toda la plataforma se gestionan en `/plataforma/condominios/`, accesible **solo** a `request.user.is_superuser` (un `ADMIN` de edificio recibe 403). Alta con membresía `ADMIN` automática, baja lógica (`activo=False`, nunca DELETE, Ley 21.442) y reactivación.
5. **Seguridad Web:**
   - `CSRF_COOKIE_HTTPONLY = False` (o meta tag CSRF) para que `fetch()` en React envíe `X-CSRFToken`, manteniendo protección CSRF estricta en todos los `POST`/`PATCH`/`DELETE`.
   - `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` configurados vía `.env` en `prod.py`.

---

## 6. Contratos API REST (`/api/v1/`)

Todos los endpoints requieren sesión autenticada + `condominio_activo` válido.

| Método | Endpoint | Roles Permitidos | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/parking/status/` | `ADMIN`, `CONSERJE`, `COMITE` | Capacidad total, bloqueados, operativa, ocupados y cupos libres. |
| `GET` | `/api/v1/parking/blocks/` | `ADMIN`, `CONSERJE`, `COMITE` | Lista bloqueos activos de estacionamiento. |
| `POST` | `/api/v1/parking/blocks/` | `ADMIN`, `CONSERJE` | Crea bloqueo por mantención (`cantidad_bloqueada`, `motivo`). |
| `PATCH` | `/api/v1/parking/blocks/<id>/` | `ADMIN`, `CONSERJE` | Libera o actualiza bloqueo (`activo: false`). |
| `GET` | `/api/v1/visits/active/` | `ADMIN`, `CONSERJE`, `COMITE` | Visitas activas (`fecha_salida__isnull=True`, peatonales, técnicas y vehiculares) con datos de estacionamiento si aplica. |
| `POST` | `/api/v1/visits/<id>/checkout/` | `ADMIN`, `CONSERJE` | Registra `fecha_salida=now()` para cualquier visita (peatonal, técnica o vehicular). Si tiene `EstacionamientoVisita` asociado, evalúa `tiempo_excedido` y libera el cupo automáticamente. |

### Ejemplo de Respuestas JSON
- **`GET /api/v1/parking/status/`**:
  ```json
  {
    "condominio_id": 1,
    "condominio_nombre": "Condominio Parque Gambino",
    "capacidad_total": 10,
    "bloqueados_mantencion": 1,
    "capacidad_operativa": 9,
    "ocupados_actuales": 3,
    "cupos_libres": 6
  }
  ```
- **`GET /api/v1/visits/active/`**:
  ```json
  [
    {
      "id": 42,
      "nombre_visitante": "Juan Pérez",
      "rut_documento": "12.345.678-5",
      "tipo_visita": "RESIDENTE",
      "unidad_label": "Torre A - Depto 402",
      "estado_autorizacion": "AUTORIZADO_LLAMADA",
      "fecha_ingreso": "2026-12-02T10:30:00-03:00",
      "estacionamiento": {
        "patente": "ABCD12",
        "numero_box": "V-03",
        "hora_inicio": "2026-12-02T10:30:00-03:00",
        "hora_limite": "2026-12-02T14:30:00-03:00",
        "tiempo_excedido": false
      }
    }
  ]
  ```

### Endpoints de Apoyo en Conserjería (JSON)

Además de `/api/v1/`, la consola de conserjería consume endpoints JSON ligeros (protegidos por sesión + CSRF + `condominio_activo`):

| Método | Endpoint | Roles | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/conserjeria/api/unidad/<id>/residentes/` | ADMIN, CONSERJE | Residentes (con teléfonos) y pre-autorizaciones vigentes de hoy de la unidad (validación telefónica cruzada). |
| `GET` | `/conserjeria/api/unidad/<id>/preautorizacion/?rut=` | ADMIN, CONSERJE | Detección en vivo de pre-autorización vigente (unidad + RUT + hoy, no usada). |
| `GET` | `/conserjeria/api/visitante/?rut=` | ADMIN, CONSERJE | Visitante frecuente más reciente dentro de la ventana de retención (autocompletado RUT/QR). |

---

## 7. Módulos Frontend: React (Vite) + Django Templates (Tailwind)

1. **Integración Vite + Django:**
   - `frontend/vite.config.js` compila hacia `static/frontend/` con nombres determinísticos (`parking-console.js` y `parking-console.css`, o manifest) para ser cargados con `{% static 'frontend/parking-console.js' %}` dentro de `templates/conserjeria/consola.html`.
2. **Componentes React:**
   - `ParkingStatsHeader`: Tarjetas **Totales / Operativos / Ocupados / Libres** + botón de mantención.
   - `ActiveVisitsTable`: Filtro instantáneo por patente/nombre/depto y listado en tiempo real.
   - `CountdownBadge`: Calcula diferencia contra `hora_limite` cada 1 segundo:
     - Verde: `> 30 min` restantes.
     - Amarillo: `<= 30 min` restantes.
     - Rojo parpadeante (`animate-pulse`): tiempo excedido (`<= 0`).
   - `MaintenanceModal`: Formulario para crear/liberar bloqueos vía `POST/PATCH /api/v1/parking/blocks/`.
3. **Mantenedor de estacionamientos (solo ADMIN):** CRUD en `/admin-edificio/estacionamientos/` con `TenantQuerySetMixin` (`tenant_lookup='condominio'`) y `RoleRequiredMixin(['ADMIN'])`. `EstacionamientoForm.clean()` exige `motivo` si `bloqueado=True` y lo limpia si se desbloquea; `VisitaForm.clean()` rechaza un `numero_box` que coincida (`numero__iexact`) con un espacio bloqueado del condominio. `AuditLog` en crear/actualizar/eliminar. UI responsive con badges Disponible/Bloqueado y `← Volver` (`Alt+ArrowLeft`). El **inventario es la fuente de verdad**: `capacidad_total()` usa `count(Estacionamiento)` cuando hay filas y el campo `Condominio.capacidad_estacionamientos_total` solo como fallback (ya no se expone en la configuración). Los espacios bloqueados cuentan en Totales y se descuentan de Operativos/Libres; los bloqueos estructurales y temporales son **aditivos** (documentado en `apps/parking/services.py`). La consola React ya consume `capacidad_total`/`capacidad_operativa`/`cupos_libres` del endpoint; se eliminaron el botón "Ajustar mantención" y `MaintenanceModal.jsx` porque el bloqueo temporal se gestiona en el mantenedor.

4. **UX Keyboard-First, Sistema Visual SaaS y Tema Claro/Oscuro:**
   - **Identidad Visual y Logotipo:** Estética SaaS moderna alineada exactamente al logotipo oficial de **MiUmbral** (edificios + puerta/umbral + doble check): degradado **Azul Cian `#0EA5E9` → Verde Esmeralda `#10B981`** sobre **Azul Pizarra `#0F172A` / `#1E293B`** (en modo oscuro y panel izquierdo de login) o **`#F8FAFC`** (en modo claro), con tarjetas `rounded-2xl` y sombras suaves. El isotipo vectorial transparente vive en `static/img/logo-mark.svg` (acompañado del wordmark `Mi` + **`Umbral`** adaptativo a claro/oscuro) y el arte original en `static/img/logo-brand.jpg`.
   - **Navegación y Consola:** Navbar con enlace activo resaltado, pill de comunidad/rol, botón rápido `+ Nueva Visita (F2)`, tarjetas KPI con iconos y barra de ocupación, chips legibles para estados de autorización (`Llamada OK`, `Pre-autorizado`, `Pendiente`) y placas de patente en fuente monoespaciada.
   - **Login Split-Screen:** Pantalla de acceso moderna en 2 columnas (propuesta de valor + tarjeta de login).
   - **Formulario de Conserjería en vivo:** `visita_form.html` muestra residentes + teléfonos y pre-autorizaciones de hoy de la unidad; al digitar/escanear el RUT (debounce 300 ms) detecta en vivo la pre-autorización (banner verde + `PRE_AUTORIZADO`) y, como fallback, autocompleta el visitante frecuente (nombre/empresa/especialidad) con el aviso "Visitante frecuente (última visita: …)". Soporta RUT escrito o cadena QR `RUN=...`.
   - **Errores de validación accesibles:** inputs con error reciben borde rojo (`field-error`), bloques `role="alert"` con icono y banner superior resumen; `messages` de Django se muestran como alertas de éxito/error/aviso/info.
   - **Full responsive:** breakpoint único `md`=768px; navbar con menú hamburguesa en móvil, consola React con tarjetas en móvil y tabla en desktop, tablas con `overflow-x-auto` y grids adaptables.
   - Atajos globales: `F2`/`Alt+N` (Nueva visita), `F3`/`Alt+T` (Visita técnica), `F4`/`Alt+S` (Buscar salida), `Alt+P` (Ajustar estacionamientos), `Alt+ArrowLeft` / `Esc` (Volver a vista padre en sub-vistas sin modal, usando `data-back-url` seguro para no salir de la aplicación).
   - Switch Sol/Luna en `base.html` usando clase `dark` en `<html>` persistida en `localStorage`.

---

## 8. Cumplimiento Ley N° 21.442, Pre-Autorizaciones y PFM

- **Consumo de Pre-Autorizaciones en Conserjería:** Al ingresar RUT y Unidad en el formulario de visita, el sistema consulta si existe una `PreAutorizacion` vigente (`fecha_programada == hoy`, `utilizada == False`). Si existe, pre-selecciona `estado_autorizacion = 'PRE_AUTORIZADO'`, muestra aviso al conserje y al confirmar el ingreso marca `utilizada = True` dejando registro en `AuditLog`.
- **`purge_expired_visits`:** Comando Django que recorre cada `Condominio`, toma `meses_retencion_datos` (default 12), selecciona visitas con `fecha_ingreso < now() - relativedelta(months=meses)` y `anonimizado=False`, reemplaza `nombre_visitante="ANONIMIZADO"`, `rut_documento="ANONIMIZADO"`, `estacionamiento.patente="ANON"`, marca `anonimizado=True` y registra evento en `AuditLog`.
- **Ventana de retención reutilizada (autocompletado):** el autocompletado de visitantes frecuentes (`visitante_reciente`) respeta la misma ventana `meses_retencion_datos` y excluye visitas `anonimizado=True`, de modo que un dato purgado por Ley 21.442 nunca vuelve a autocompletarse ni exponerse.
- **`seed_demo_data`:** Crea 2 condominios (*Condominio Parque Gambino* y *Edificio Mirador Santiago*), usuarios de prueba para los 4 roles (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`, más un admin multi-comunidad), torres, unidades, residentes, visitas activas (en regla, próxima a vencer, excedida, técnica) y bloqueos.

---

## 9. Riesgos Técnicos y Mitigaciones

1. **Conflictos de Teclas de Función (`F2`/`F3`/`F4`) en Navegadores:** Algunos navegadores o sistemas operativos interceptan `F3` (buscar) o `F4`. **Mitigación:** Capturar con `event.preventDefault()` cuando el foco está en la consola y proveer siempre los alias `Alt+N`, `Alt+T`, `Alt+S` y `Alt+P`.
2. **Lectura de CSRF Token desde React (`CSRF_COOKIE_HTTPONLY = False`):** Necesario si React lee `csrftoken` de `document.cookie` (alternativa: `<meta name="csrf-token">` en `consola.html`). **Mitigación:** Mantener `SameSite='Lax'`, `CSRF_TRUSTED_ORIGINS` estricto en `prod.py` y cero uso de `dangerouslySetInnerHTML` o `mark_safe` para prevenir XSS.
3. **Desfase de Reloj Cliente vs. Servidor en `CountdownBadge`:** **Mitigación:** El backend envía `hora_limite` en formato ISO-8601 con zona horaria (`America/Santiago`) y la respuesta incluye la hora del servidor si se requiere calcular offset.
