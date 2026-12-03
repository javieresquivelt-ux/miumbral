# Plan Maestro de Ejecución (`task.md`) — MiUmbral

> Estado actual: **Completado — Todos los hitos (1–6) implementados y verificados**

---

## Hito 1: Gobernanza, Entorno Base, Tailwind Base y Contenerización
- [x] **1.1 Inicializar repositorio Git y archivos base de entorno**
  - **Archivos:** `.gitignore`, `.env.example`, `requirements.txt`
  - **Detalle:** Configurar exclusiones (`.env`, `venv/`, `node_modules/`, `static/frontend/`, `__pycache__/`). Documentar variables en `.env.example`. Pinear versiones exactas de Django 5.x, DRF, psycopg, gunicorn, python-dateutil.
  - **Criterio de aceptación:** `git status` limpio sin secretos ni temporales.
  - **Commit:** `chore: initialize repository config, gitignore, env example and pinned requirements`

- [x] **1.2 Crear proyecto Django modular, settings por entorno y `base.html` con Tailwind + Tema Claro/Oscuro**
  - **Archivos:** `manage.py`, `config/__init__.py`, `config/settings/{base,dev,prod}.py`, `config/urls.py`, `config/wsgi.py`, `templates/base.html`, `static/js/theme-toggle.js`
  - **Detalle:** Configurar `AUTH_USER_MODEL = 'accounts.User'`, `TIME_ZONE = 'America/Santiago'`, `LANGUAGE_CODE = 'es-cl'`, cabeceras de seguridad en `prod.py`, y `base.html` con Tailwind CSS (`darkMode: 'class'`) + interruptor Sol/Luna persistente en `localStorage` desde el inicio.
  - **Criterio de aceptación:** Scaffolding Django modular generado; la verificación `python manage.py check` se difiere al cierre de 2.2.
  - **Commit:** `chore(config): scaffold modular Django 5 settings and base layout with dark/light theme`

- [x] **1.3 Configurar Docker y Docker Compose**
  - **Archivos:** `Dockerfile`, `docker-compose.yml`, `docker/nginx/default.conf`
  - **Detalle:** Servicios `db` (PostgreSQL 16), `web` (Python 3.12 + Gunicorn) y `nginx` (reverse proxy con soporte static y SSL).
  - **Criterio de aceptación:** `docker compose config` valida sin errores de sintaxis.
  - **Commit:** `chore(docker): add Dockerfile, compose stack with postgres, gunicorn and nginx`

---

## Hito 2: Núcleo Multi-Comunidad, Autenticación, RBAC y Seed Inicial
- [x] **2.1 Modelos `Condominio`, `AuditLog`, validador RUT Módulo 11 y tests unitarios**
  - **Archivos:** `apps/core/models.py`, `apps/core/migrations/0001_initial.py`, `apps/core/services.py`, `apps/core/validators.py`, `tests/test_rut_validator.py`
  - **Detalle:** Modelo `Condominio` (capacidad=10, retención=12 meses), `AuditLog` inmutable, `registrar_audit_log()`, `validar_rut_chileno` y `formatear_rut`.
  - **Criterio de aceptación:** `makemigrations` + `migrate` verificados; `python manage.py test tests.test_rut_validator` pasa.
  - **Commit:** `feat(core): add Condominio, AuditLog, RUT Mod-11 validator, migrations and unit tests`

- [x] **2.2 `User`, `MembresiaCondominio`, login único, selector de comunidad y `seed_demo_data` base**
  - **Archivos:** `apps/accounts/{models,forms,views,urls}.py`, `apps/accounts/migrations/0001_initial.py`, `templates/accounts/{login,select_condominio}.html`, `apps/core/management/commands/seed_demo_data.py`
  - **Detalle:** Login en `/login/`. 1 membresía activa -> asigna `request.session['condominio_id']` y redirige según rol. >= 2 membresías -> selector de comunidad + cambio desde navbar. Versión inicial de `seed_demo_data` crea *Condominio Parque Gambino*, *Edificio Mirador Santiago* y usuarios de prueba para los 4 roles.
  - **Criterio de aceptación:** `python manage.py check` pasa sin errores; `makemigrations` + `migrate` verificados; `seed_demo_data` ejecuta idempotentemente y login redirige correctamente.
  - **Commit:** `feat(accounts): implement User, MembresiaCondominio, login, community selector and base seed`

- [x] **2.3a `CondominioContextMiddleware`, `TenantQuerySetMixin`, `RoleRequiredMixin` (Django) y test anti-IDOR**
  - **Archivos:** `apps/core/middleware.py`, `apps/core/mixins.py`, `tests/test_tenant_isolation.py`
  - **Detalle:** Inyección de `request.condominio_activo` y `request.membresia_activa`, filtrado obligatorio por condominio en CBVs y control de roles (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`). En esta tarea el test valida el mecanismo de forma unitaria (`filter` por condominio y `403` sin membresía); la validación end-to-end anti-IDOR sobre vistas/API se consolida en 4.2 y 6.1.
  - **Criterio de aceptación:** `python manage.py test tests.test_tenant_isolation` verifica bloqueo (`403`/aislamiento) entre condominios.
  - **Commit:** `feat(core): add CondominioContextMiddleware, TenantQuerySetMixin, RBAC mixins and isolation tests`

---

## Hito 3: Unidades, Residentes y Libro de Visitas Digital
- [x] **3.1 Modelos y mantenedores de `Torre`, `Unidad` y `Residente`**
  - **Dependencia:** Hito 2 completo.
  - **Archivos:** `apps/units/{models,forms,views,urls}.py`, `apps/units/migrations/0001_initial.py`, `templates/units/unidades_list.html`
  - **Detalle:** CRUD protegido por `TenantQuerySetMixin` (`torre__condominio`) y rol `ADMIN`, mostrando teléfonos de contacto por departamento.
  - **Criterio de aceptación:** `makemigrations` + `migrate` verificados; Admin gestiona torres/unidades/residentes aislados a su condominio.
  - **Commit:** `feat(units): add Torre, Unidad, Residente models, migrations and tenant-isolated CRUD`

- [x] **3.2 Modelos `Visita`, `PreAutorizacion`, registro en Conserjería (con consumo de pre-autorización) y tests**
  - **Dependencia:** Hito 3.1.
  - **Archivos:** `apps/visits/{models,forms,views,urls}.py`, `apps/visits/migrations/0001_initial.py`, `templates/conserjeria/visita_form.html`, `tests/test_visits_flow.py`
  - **Detalle:** Tipos de visita (`RESIDENTE`, `SALA_EVENTOS`, `TECNICA`), validación RUT, consulta dinámica de residentes/teléfonos para validación cruzada telefónica y detección/consumo automático de `PreAutorizacion` vigente (`utilizada=True`, `estado_autorizacion='PRE_AUTORIZADO'`).
  - **Criterio de aceptación:** `makemigrations` + `migrate` verificados; `tests.test_visits_flow` valida registro, validación cruzada y consumo de pre-autorización.
  - **Commit:** `feat(visits): implement visitor log, phone cross-validation, pre-auth consumption and tests`

- [x] **3.3 Portal Residente, Panel Comité (Solo Lectura) y Panel Admin**
  - **Dependencia:** Hito 3.2.
  - **Archivos:** `templates/units/residente_portal.html`, `templates/comite/auditoria.html`, `templates/admin_edificio/configuracion.html`, vistas correspondientes
  - **Detalle:** Residente gestiona teléfonos, crea pre-autorizaciones y ve su historial. Comité visualiza métricas, excesos de 4h y `AuditLog` en solo lectura. Admin configura capacidad y meses de retención.
  - **Criterio de aceptación:** Cada rol accede solo a sus vistas permitidas (`403` en accesos indebidos).
  - **Commit:** `feat(roles): add Resident portal, read-only Committee audit view and Admin settings`

---

## Hito 4: API REST (DRF) y Consola React en Tiempo Real (Estacionamientos 4h)
- [x] **4.1 Modelos `EstacionamientoVisita`, `BloqueoEstacionamiento` y servicio de capacidad**
  - **Dependencia explícita:** Hito 3.2 (`EstacionamientoVisita` referencia a `Visita`).
  - **Archivos:** `apps/parking/models.py`, `apps/parking/migrations/0001_initial.py`, `apps/parking/services.py`
  - **Detalle:** Cálculo de `capacidad_operativa = capacidad_total - sum(bloqueos_activos)` y `cupos_libres = max(0, capacidad_operativa - ocupados_actuales)`. Integrar validación de `cupos_libres > 0` al registrar visita vehicular en 3.2.
  - **Criterio de aceptación:** `makemigrations` + `migrate` verificados; servicio calcula cupos y bloquea ingresos con `cupos_libres == 0`.
  - **Commit:** `feat(parking): add EstacionamientoVisita, BloqueoEstacionamiento models, migrations and capacity service`

- [x] **4.2 Permisos DRF (`apps/core/permissions.py`), Serializers, Endpoints `/api/v1/` y tests de API + aislamiento**
  - **Dependencia:** Hito 4.1.
  - **Archivos:** `apps/core/permissions.py`, `apps/parking/{serializers,api_views,urls}.py`, `apps/visits/{serializers,api_views}.py`, `config/urls.py`, `tests/test_parking_api.py`
  - **Detalle:** Endpoints `GET /api/v1/parking/status/`, `GET/POST /api/v1/parking/blocks/`, `PATCH /api/v1/parking/blocks/<id>/`, `GET /api/v1/visits/active/`, `POST /api/v1/visits/<id>/checkout/` (unificado para visita peatonal/técnica/vehicular; libera estacionamiento si existe y marca `tiempo_excedido`).
  - **Criterio de aceptación:** `python manage.py test tests.test_parking_api` pasa verificando JSON, permisos por rol y aislamiento multi-condominio.
  - **Commit:** `feat(api): expose DRF endpoints with RBAC/tenant permissions and API tests`

- [x] **4.3 Construir Consola React + Vite e integrarla en Conserjería**
  - **Dependencia:** Hito 4.2.
  - **Archivos:** `frontend/{package.json,vite.config.js,index.html}`, `frontend/src/{main.jsx,App.jsx}`, `frontend/src/api/client.js`, `frontend/src/components/{ParkingStatsHeader,ActiveVisitsTable,CountdownBadge,MaintenanceModal}.jsx`, `templates/conserjeria/consola.html`
  - **Detalle:** Temporizador regresivo de 4h en vivo (Verde `>30m`, Amarillo `<=30m`, Rojo parpadeante excedido), checkout inmediato con `X-CSRFToken`, modal de mantención y filtro rápido.
  - **Criterio de aceptación:** `npm run build` genera bundle en `static/frontend/` y la consola React consume datos reales de DRF en `/conserjeria/consola/`.
  - **Commit:** `feat(frontend): build React+Vite real-time 4h parking and active visits console`

---

## Hito 5: UX Keyboard-First y Cumplimiento Ley 21.442 (Purga + Seed Completo)
- [x] **5.1 Implementar atajos globales *Keyboard-First* en consola y vistas operativas**
  - **Archivos:** `static/js/keyboard-shortcuts.js`, actualización en `templates/base.html` y `templates/conserjeria/`
  - **Detalle:** Atajos `F2`/`Alt+N` (Nueva visita), `F3`/`Alt+T` (Visita técnica), `F4`/`Alt+S` (Buscar salida), `Alt+P` (Ajustar estacionamientos), `Esc` (Cerrar modales) con `preventDefault()` seguro.
  - **Criterio de aceptación:** Atajos y navegación `Tab`/`Enter` verificados en consola y formularios.
  - **Commit:** `feat(ui): add keyboard-first global shortcuts with safe browser fallbacks`

- [x] **5.2 Implementar `purge_expired_visits` y ampliar `seed_demo_data` completo + tests**
  - **Archivos:** `apps/core/management/commands/purge_expired_visits.py`, `apps/core/management/commands/seed_demo_data.py`, `tests/test_purge_command.py`
  - **Detalle:** Anonimización respetando `meses_retencion_datos` por condominio. Ampliar `seed_demo_data` con torres, unidades, residentes, visitas activas (normal, técnica, vehículo en regla, próximo a vencer, excedido) y bloqueos en ambas comunidades.
  - **Criterio de aceptación:** `python manage.py test tests.test_purge_command` pasa y `seed_demo_data` genera escenario completo idempotente.
  - **Commit:** `feat(core): add purge_expired_visits (Ley 21.442), full demo seed and purge tests`

---

## Hito 6: Consolidación de Tests, Despliegue HTTPS y Demo Reproducible PFM
- [x] **6.1 Consolidación de Suite de Tests y Verificación de Regresión**
  - **Archivos:** `tests/`
  - **Detalle:** Ejecutar suite completa `python manage.py test` y verificar cobertura de los 6 flujos core, RBAC, anti-IDOR y API DRF.
  - **Criterio de aceptación:** 100% de tests pasando sin errores ni warnings críticos.
  - **Commit:** `test: verify full regression suite across all apps and tenant isolation`

- [x] **6.2 Despliegue en Producción (VPS Hostinger + Docker + Nginx HTTPS)**
  - **Archivos:** `.env` (solo en servidor, nunca en Git), `docker/nginx/default.conf`, `config/settings/prod.py`
  - **Detalle:** Ejecutar `npm run build`, `collectstatic`, `migrate`, `seed_demo_data`, configurar `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` y certificado SSL para `cystec.cloud` / `miumbral.cl`.
  - **Criterio de aceptación:** URL pública HTTPS accesible; login funcional por rol y consola React cargando datos reales desde DRF en producción.
  - **Commit:** `chore(deploy): finalize production nginx SSL and env configuration`

- [x] **6.3 Documentación final (`README.md`, `memory.md`) y Guía de Demo Reproducible**
  - **Archivos:** `README.md`, `memory.md`
  - **Detalle:** Completar credenciales de prueba por rol, URL pública, checklist de seguridad PFM, guía reproducible de demo (`docker compose up` + `seed_demo_data` + guion de 5 min para video/defensa) y registro final de decisiones y uso de IA para la Memoria PDF.
  - **Criterio de aceptación:** `README.md` y `memory.md` verificados al 100% contra `Guia_PFM_FullStack_v2.pdf`.
  - **Commit:** `docs: complete README, reproducible demo guide, security checklist and PFM memory log`

---

## Mejoras Post-Cierre (UX — detectadas en prueba manual)
- [x] **7.1 Redirección de la raíz `/` a login o dashboard por rol**
  - **Archivos:** `config/urls.py`, `apps/accounts/views.py`
  - **Detalle:** La raíz mostraba un placeholder ("MiUmbral — en construcción"). Se reemplazó por `home_view`, que redirige a `/login/`, al selector de comunidad (si hay sesión multi-comunidad sin comunidad activa) o al dashboard del rol (`url_por_rol`). Se renombró `_url_por_rol` → `url_por_rol` (uso compartido).
  - **Commit:** `feat(core): redirect root URL to login or role dashboard`

- [x] **7.2 Barra de navegación por rol en `base.html`**
  - **Archivos:** `templates/base.html`
  - **Detalle:** El layout base solo tenía el logo y el toggle de tema, dejando al usuario sin forma de navegar entre módulos. Se añadió un menú según `request.membresia_activa.rol` (ADMIN: Configuración/Unidades/Consola/Registrar visita; CONSERJE: Consola/Registrar visita; COMITE: Auditoría; RESIDENTE: Portal), además del condominio/rol actual, "Cambiar comunidad" (si hay más de una membresía) y "Salir" (POST a logout).
  - **Commit:** `feat(ui): add role-aware navigation menu to base layout`

- [x] **7.3 Rediseño UI/UX Moderno (Sistema Visual SaaS, Logotipo Oficial, Login Split y Consola React)**
  - **Archivos:** `static/img/logo-mark.svg`, `static/img/logo-brand.jpg`, `templates/base.html`, `templates/accounts/login.html`, `templates/accounts/select_condominio.html`, `templates/conserjeria/visita_form.html`, `templates/units/{unidades_list,residente_portal}.html`, `templates/comite/auditoria.html`, `templates/admin_edificio/configuracion.html`, `frontend/src/App.jsx`, `frontend/src/components/{ParkingStatsHeader,ActiveVisitsTable,CountdownBadge,MaintenanceModal}.jsx`
  - **Detalle:**
    1. **Identidad de Marca y Logo:** Usar el isotipo vectorial transparente `static/img/logo-mark.svg` (edificios + puerta + doble check en degradado `#0EA5E9 → #10B981`) + wordmark `Mi`**`Umbral`** adaptativo a claro/oscuro en `base.html` y `login.html` (y `logo-brand.jpg` como referencia/hero oscuro si aplica). Paleta **Sky `#0EA5E9` + Emerald `#10B981` + Slate `#0F172A`**, tarjetas `rounded-2xl` con sombras suaves y estados activos en el navbar.
    2. **Login Split-Screen:** Rediseñar `login.html` en dos columnas estilo SaaS moderno (izquierda: marca, beneficios para condominios y Ley 21.442; derecha: tarjeta de acceso limpia con inputs con focus ring y CTA esmeralda).
    3. **Consola React (`frontend/`):** Tarjetas KPI con iconos SVG, colores semánticos y barra de progreso de ocupación; botón `+ Nueva Visita (F2)` y `Ajustar mantención` estilizados; buscador prominente con icono de lupa; chips legibles para autorización (`Llamada OK`, `Pre-autorizado`, `Pendiente`); patente estilo placa (`font-mono`); botón `Salida` estilizado. Recompilar con `npm run build`.
    4. **Consistencia en Mantenedores y Portales:** Aplicar el mismo sistema visual (cards, tablas, inputs y botones) a `visita_form.html`, `unidades_list.html`, `residente_portal.html`, `auditoria.html` y `configuracion.html`, manteniendo soporte Claro/Oscuro (`dark:`).
  - **Criterio de aceptación:** `npm run build` OK, `python manage.py test` pasa al 100%, sin regresiones en atajos ni funcionalidad.
  - **Commit:** `feat(ui): modernize SaaS design system, split login, logo slot and React console`

- [x] **7.4 Mantenedor de Usuarios y Roles por Condominio (`/admin-edificio/usuarios/`)**
  - **Archivos:** `apps/accounts/admin.py`, `apps/core/admin.py`, `apps/accounts/{forms,views,urls}.py`, `templates/admin_edificio/{usuarios_list,usuario_form}.html`, `templates/base.html`, `tests/test_accounts_management.py`
  - **Detalle:**
    1. **Vista ADMIN aislada:** Listar `MembresiaCondominio` del `request.condominio_activo`. Crear usuario nuevo o vincular uno existente asignándole rol (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`).
    2. **Edición segura:** Cambiar rol o activar/desactivar membresía (impidiendo que el `ADMIN` actual se desactive o quite su propio rol `ADMIN`). Registrar acciones en `AuditLog`.
    3. **Navbar y Django Admin:** Enlace `Usuarios` en `base.html` para rol `ADMIN`, y registro de `Condominio`, `User`, `MembresiaCondominio` en `/admin/`.
  - **Criterio de aceptación:** Tests de creación, edición, auto-protección del admin y aislamiento anti-IDOR entre condominios pasan al 100%.
  - **Commit:** `feat(accounts): add tenant-isolated user and role management for ADMIN`

- [x] **7.5 Botones de Retroceso y Navegación Keyboard-First (`← Volver`)**
  - **Archivos:** `templates/base.html`, `templates/conserjeria/visita_form.html`, `templates/units/{object_form,object_confirm_delete,unidades_list,residente_portal}.html`, `templates/admin_edificio/{configuracion,usuarios_list,usuario_form}.html`, `templates/accounts/select_condominio.html`, `static/js/keyboard-shortcuts.js`
  - **Detalle:**
    1. **Botón `← Volver` explícito:** Incluir un botón/enlace `← Volver` accesible con `Tab`+`Enter` en todas las vistas secundarias y formularios (apuntando a una URL padre segura vía `back_url` o ruta explícita, evitando `history.back()` ciego).
    2. **Atajo de teclado:** Soportar `Alt+ArrowLeft` (y `Esc` cuando no haya modal abierto ni foco en un input activo) en `keyboard-shortcuts.js` para activar el botón `[data-back-url]` de la vista actual.
  - **Criterio de aceptación:** Navegación completa ida y vuelta por teclado (`Tab`/`Enter` y `Alt+ArrowLeft`) verificada sin regresiones en tests.
  - **Commit:** `feat(ui): add accessible back navigation buttons and keyboard shortcut`

- [x] **7.6 Diseño Full Responsive (Móvil 360px, Tablet 768px y Desktop) en Claro/Oscuro**
  - **Archivos:** `templates/base.html`, `static/js/mobile-menu.js`, `frontend/src/index.css`, `frontend/src/components/{ParkingStatsHeader,ActiveVisitsTable}.jsx`, `templates/admin_edificio/usuarios_list.html`, `templates/units/{unidades_list,residente_portal}.html`, `templates/comite/auditoria.html`, `templates/accounts/login.html`
  - **Decisiones confirmadas (Planificador ↔ Ejecutor):**
    1. **Breakpoint único `768px` (`md`)** en toda la app (estandarizar `720px` → `768px` en `frontend/src/index.css`).
    2. **Consola React autocontenida en `index.css`:** Sin clases Tailwind nuevas en JSX; usar `.visits-cards` (`< 768px`) y `.visits-table` (`>= 768px`) reutilizando chips/badges y filtrado existentes.
    3. **Navbar móvil (`base.html` + `mobile-menu.js`):** Mantener visible el CTA compacto `+ Nueva visita` (para `ADMIN`/`CONSERJE`) + toggle Sol/Luna + botón hamburguesa (`aria-expanded`/`aria-controls`); enlaces, `Cambiar` y `Salir` dentro del panel móvil. `mobile-menu.js` cierra con `Esc` llamando `stopPropagation()` para no colisionar con `keyboard-shortcuts.js`.
    4. **Templates Django:** `overflow-x-auto` con `min-w` limpio en `usuarios_list.html`; `flex-col sm:flex-row` / `flex-wrap` en `unidades_list.html` y `residente_portal.html`; `grid-cols-1 sm:grid-cols-2` en `auditoria.html`; ajuste de padding `p-4 sm:p-6` en `login.html`.
  - **Criterio de aceptación:** `npm run build`, `python manage.py check`, `python manage.py test` (47 tests OK) y checklist visual manual en `360px`, `768px` y `1280px` (Claro y Oscuro) sin desborde horizontal, registrado en `memory.md`.
  - **Commit:** `feat(ui): make navbar, React console and templates full responsive`

- [x] **7.7 Corrección `FieldError` en edición/eliminación de Unidades y Residentes**
  - **Archivos:** `apps/units/views.py`
  - **Detalle:** `UnidadUpdateView`, `UnidadDeleteView` (`tenant_lookup = "torre__condominio"`) y `ResidenteUpdateView`, `ResidenteDeleteView` (`tenant_lookup = "unidad__torre__condominio"`) heredaban de `TenantQuerySetMixin` sin sobreescribir `tenant_lookup`.
  - **Criterio de aceptación:** Edición y eliminación de unidades/residentes sin `FieldError`; 47 tests OK.
  - **Commit:** `fix(units): set tenant_lookup on Unidad and Residente update/delete views`

- [x] **7.8 Aislamiento y UX del campo Usuario en `ResidenteForm`**
  - **Archivos:** `apps/units/forms.py`, `tests/test_tenant_isolation.py`
  - **Detalle:**
    1. **Aislamiento multi-comunidad (`rol=RESIDENTE`):** Filtrar `self.fields["user"].queryset` por `membresias__condominio=condominio`, `membresias__activo=True` y `membresias__rol=MembresiaCondominio.Rol.RESIDENTE` (con `.distinct()`). En edición, unir `User.objects.filter(pk=self.instance.user_id)` para no romper registros previos.
    2. **Etiqueta y opción vacía legibles:** `label = "Cuenta de acceso (Portal Residente)"`, `help_text` claro y `empty_label = "Sin cuenta (solo teléfono para conserjería)"`.
    3. **Preselección segura para carga ágil:** Al crear (`not self.instance.pk`), preseleccionar el candidato si existe **exactamente 1** usuario `RESIDENTE` en el condominio activo; si hay 0 o >1, dejar vacío por defecto.
    4. **Test anti-IDOR:** Añadir `ResidenteFormIsolationTests` en `tests/test_tenant_isolation.py`.
  - **Criterio de aceptación:** `python manage.py test` pasa al 100% y el selector solo lista cuentas `RESIDENTE` del condominio activo.
  - **Commit:** `fix(units): isolate Residente user field by active condominio`

- [x] **7.9 Alta Opcional Unificada de Cuenta Portal desde `ResidenteForm`**
  - **Archivos:** `apps/units/forms.py`, `apps/units/views.py`, `templates/units/object_form.html`, `tests/test_tenant_isolation.py`
  - **Detalle:**
    1. **Check desactivado por defecto:** En `ResidenteForm` (creación y edición sin usuario vinculado), añadir checkbox `crear_acceso_portal` **desactivado por defecto** (`initial=False`) para agilizar la carga masiva inicial (solo Unidad + Nombre + Teléfonos).
    2. **Campos condicionales:** Al marcar `crear_acceso_portal`, mostrar en la UI los campos `nuevo_username`, `nuevo_email` (opcional) y `nueva_password` (y validar en `clean()` que si está marcado se ingresen `nuevo_username` y `nueva_password`, que `nuevo_username` no exista ya, y que no se haya elegido simultáneamente otra cuenta en el dropdown `user`).
    3. **Transacción atómica:** Al guardar (`ResidenteCreateView` / `ResidenteUpdateView`), dentro de `transaction.atomic()`, crear el `User` (con `first_name`/`last_name` derivados de `nombre_completo`), crear `MembresiaCondominio(user=user, condominio=condominio_activo, rol=RESIDENTE, activo=True)`, vincular `residente.user = user` y registrar en `AuditLog`. Si el residente queda sin cuenta en la carga inicial, podrá vincularse luego desde `Usuarios` o editando el residente.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` (incluyendo tests de alta solo teléfono, alta con cuenta automática `RESIDENTE` y validación de username duplicado) pasan al 100%.
  - **Commit:** `feat(units): allow optional automatic RESIDENTE user creation from ResidenteForm`

- [x] **7.10 UI/UX Profesional de Errores de Validación, Borde Rojo en Inputs y Alertas**
  - **Archivos:** `templates/base.html`, `templates/conserjeria/visita_form.html`, `templates/units/{object_form,residente_portal}.html`, `templates/admin_edificio/{usuario_form,configuracion}.html`, `templates/accounts/login.html`, `tests/test_visits_flow.py`
  - **Causa detectada:** Los formularios envolvían `{{ field.errors }}` (que renderiza `<ul class="errorlist">`) dentro de `<p class="text-red-600">`. En HTML un `<ul>` cierra el `<p>` padre automáticamente, dejando los mensajes de error sin color ni contraste (blanco en dark mode). Además faltaban `non_field_errors` en `visita_form.html`/`configuracion.html` y borde rojo en inputs inválidos.
  - **Detalle:**
    1. **Estilos globales en `base.html`:** Regla CSS para `.errorlist` (rojo accesible en Claro/Oscuro), clase `.field-error input, .field-error select, .field-error textarea` (borde rojo `#ef4444` y ring rojo) y soporte de `messages` de Django (banners/toasts de éxito y error).
    2. **Renderizado válido y consistente en formularios:** Reemplazar `<p>{{ field.errors }}</p>` por `<div role="alert" class="mt-1.5 flex items-center gap-1.5 text-xs font-medium text-red-600 dark:text-red-400">` iterando `{% for error in field.errors %}` con icono SVG de alerta. Envolver inputs con error en `.field-error`.
    3. **Banner resumen y `non_field_errors`:** Añadir alerta superior roja (`role="alert"`) cuando `form.errors` o `form.non_field_errors` existan en `visita_form.html`, `configuracion.html`, `object_form.html`, `usuario_form.html`, `residente_portal.html` (reemplazando `{{ pre_form.as_p }}` por campos explícitos) y `login.html`.
    4. **Test:** Verificar en `tests/test_visits_flow.py` que un RUT inválido en `VisitaFormView` renderiza `role="alert"` y clase de error sin `<p><ul`.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%; errores visibles en rojo con icono y borde rojo en modo Claro y Oscuro.
  - **Commit:** `fix(ui): style form validation errors, invalid input borders and alert banners`

- [x] **7.11 Excluir cuentas ya asignadas en `ResidenteForm`, quitar preselección y bloquear autofill**
  - **Archivos:** `apps/units/forms.py`, `templates/units/object_form.html`, `tests/test_tenant_isolation.py`
  - **Detalle:**
    1. En `ResidenteForm._usuarios_residentes(condominio)`, filtrar cuentas `RESIDENTE` activas del condominio **excluyendo** usuarios que ya tienen un `Residente` vinculado en ese condominio (`~Q(residentes__unidad__torre__condominio=condominio)`), manteniendo `Q(pk=self.instance.user_id)` en edición.
    2. Eliminar `_preseleccionar_residente` para que al crear un residente siempre inicie en `"Sin cuenta (solo teléfono para conserjería)"`.
    3. Añadir `autocomplete="off"` en el `<form>` de `templates/units/object_form.html` y `autocomplete="new-password"` en `nueva_password` para evitar autofill del navegador en campos telefónicos.
    4. Actualizar `ResidenteFormIsolationTests` en `tests/test_tenant_isolation.py` para verificar exclusión de usuarios ya asignados y valor inicial vacío.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%; un usuario ya asignado a un departamento no aparece al crear otro residente.
  - **Commit:** `fix(units): exclude already-assigned resident users and disable browser autofill`

- [x] **7.12 Ocultar selector `Cuenta de acceso` cuando no hay cuentas `RESIDENTE` libres**
  - **Archivos:** `apps/units/forms.py`, `templates/units/object_form.html`, `tests/test_tenant_isolation.py`
  - **Detalle:**
    1. En `ResidenteForm.__init__`, si `not self.fields["user"].queryset.exists()` (y el residente no tiene `user_id` previo), eliminar el campo `user` del formulario (`del self.fields["user"]`) para no mostrar un `<select>` con una sola opción. Si sí existen cuentas `RESIDENTE` libres (o en edición con cuenta vinculada), mantenerlo visible.
    2. En `templates/units/object_form.html`, proteger el script de `#id_user` con `if (userSelect)` para evitar error JS cuando el campo `user` no esté en el DOM.
    3. Añadir test en `ResidenteFormIsolationTests` verificando que sin cuentas libres `"user" not in form.fields` y con cuentas libres `"user" in form.fields`.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `fix(units): hide user selector in ResidenteForm when no free resident accounts exist`

- [x] **7.13 Desactivar membresía `RESIDENTE` al eliminar su último departamento en el condominio**
  - **Archivos:** `apps/units/views.py`, `tests/test_residente_account.py`
  - **Detalle:**
    1. En `ResidenteDeleteView.form_valid()` (Django 5 usa `form_valid` en `DeleteView`), capturar `user = self.object.user` antes de eliminar el `Residente`.
    2. Tras eliminar, si `user is not None` y no quedan otros `Residente` activos de ese `user` en `request.condominio_activo`, desactivar su `MembresiaCondominio(user=user, condominio=condominio, rol=RESIDENTE, activo=True)` (`activo=False`) y registrar `MEMBRESIA_DESACTIVADA` en `AuditLog` (sin borrar el `User` para preservar trazabilidad Ley 21.442).
    3. Añadir test en `tests/test_residente_account.py` cubriendo: (a) baja de único residente desactiva su membresía `RESIDENTE`; (b) baja de un depto cuando tiene otro depto activo en el mismo condominio mantiene la membresía activa.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `fix(units): deactivate RESIDENTE membership when last resident profile is deleted`

- [x] **7.14 Filtros por Rol/Estado y Búsqueda en la Vista Usuarios**
  - **Archivos:** `apps/accounts/views.py`, `templates/admin_edificio/usuarios_list.html`, `tests/test_accounts_management.py`
  - **Detalle:**
    1. En `UsuariosListView.get_queryset()`, mantener el filtro obligatorio `condominio=self.request.condominio_activo` y aplicar filtros GET opcionales: `q` (búsqueda `icontains` sobre `username`, `email`, `first_name`, `last_name`), `rol` (`ADMIN`/`CONSERJE`/`COMITE`/`RESIDENTE`) y `estado` (`activo`/`inactivo`).
    2. En `get_context_data()`, exponer `q`, `rol_actual`, `estado_actual` y `roles = MembresiaCondominio.Rol.choices`.
    3. En `templates/admin_edificio/usuarios_list.html`, añadir barra de búsqueda y selectores de Rol/Estado full responsive (`flex-col sm:flex-row`, Claro/Oscuro, envío con `Enter` o al cambiar selector, y botón `Limpiar` si hay filtros activos).
    4. Añadir tests en `tests/test_accounts_management.py` validando búsqueda por usuario/correo, filtro por rol, filtro por estado y aislamiento multi-comunidad.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(accounts): add search and role/status filters to user management list`

- [x] **7.15 Vinculación explícita Residente ↔ Usuario desde Usuarios y columna Unidad**
  - **Archivos:** `apps/accounts/forms.py`, `apps/accounts/views.py`, `templates/admin_edificio/{usuarios_list,usuario_form}.html`, `tests/test_accounts_management.py`
  - **Detalle:**
    1. En `UsuarioMembresiaForm` (creación) y `MembresiaRolForm` (edición), aceptar `condominio=None` y añadir campo opcional `residente_vincular` (`ModelChoiceField` de `Residente` del `condominio` activo con `user__isnull=True, activo=True`, más el residente actual si ya está vinculado en edición, `empty_label="Sin vincular por ahora"`).
    2. En `UsuarioCreateView` y `UsuarioUpdateView`: si `rol == RESIDENTE` y se eligió `residente_vincular`, dentro de `transaction.atomic()` asignar `residente.user = user` y guardar (registrando en `AuditLog`). Si al editar cambia de rol dejando de ser `RESIDENTE` o desvincula, limpiar según corresponda sin borrar el perfil si no se pide.
    3. En `templates/admin_edificio/usuario_form.html`: mostrar el campo `residente_vincular` dinámicamente solo cuando el `<select>` de `rol` tenga valor `RESIDENTE`.
    4. En `UsuariosListView` y `templates/admin_edificio/usuarios_list.html`: precargar residentes activos del usuario en el condominio activo (`Prefetch`) y mostrar columna **Unidad** (`TORRE1 - 102`, badge ámbar `Sin unidad` para `RESIDENTE` sin asignar, o `—` para otros roles).
    5. Añadir tests en `tests/test_accounts_management.py` validando vinculación desde creación/edición en Usuarios y aislamiento multi-comunidad del selector.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(accounts): allow linking resident unit from user management and show unit column`

- [x] **7.16 Detección en Vivo de Pre-Autorizaciones en Conserjería**
  - **Archivos:** `apps/visits/services.py`, `apps/visits/views.py`, `apps/visits/urls.py`, `templates/conserjeria/visita_form.html`, `tests/test_visits_flow.py`
  - **Detalle:**
    1. **Helper compartido (`apps/visits/services.py`):** Extraer `preautorizacion_vigente(unidad, rut)` normalizando con `formatear_rut(rut)` y filtrando `fecha_programada=timezone.localdate(), utilizada=False`, reutilizado tanto en `VisitaFormView.form_valid` como en el lookup en vivo.
    2. **Endpoints con aislamiento anti-IDOR:** Extender `ResidentesUnidadView` con la clave `pre_autorizaciones` (vigentes de hoy para la unidad) y añadir endpoint server-side `GET /conserjeria/api/unidad/<id>/preautorizacion/?rut=<rut>` usando `get_object_or_404(Unidad, pk=..., torre__condominio=request.condominio_activo)`.
    3. **UX en `visita_form.html`:** Panel derecho muestra `Pre-autorizaciones de hoy` (o `"Sin pre-autorizaciones para hoy"`) con botón rápido que rellena RUT, Nombre, fija `PRE_AUTORIZADO` y muestra banner verde. En el input de RUT (debounce 300ms + blur), consulta el endpoint y muestra banner verde + autocompleta Nombre (si está vacío) + fija `PRE_AUTORIZADO` solo si el estado actual está vacío o en `PENDIENTE`.
    4. **Tests (`tests/test_visits_flow.py`):** Listado de pre-autorizaciones de hoy, lookup por RUT (con normalización), exclusión de usadas/otras fechas, y 404 anti-IDOR entre condominios.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(visits): add live pre-authorization detection and quick-fill in concierge form`

- [x] **7.17 Autocompletado de Visitantes Frecuentes (RUT / QR) según Retención Ley 21.442**
  - **Archivos:** `apps/core/validators.py`, `apps/visits/models.py`, `apps/visits/migrations/`, `apps/visits/services.py`, `apps/visits/views.py`, `apps/visits/urls.py`, `templates/conserjeria/visita_form.html`, `tests/test_visits_flow.py`
  - **Detalle:**
    1. Añadir `extraer_rut_desde_input(valor)` (soporta RUT escrito o cadena QR con `RUN=...`) y `visitante_reciente(condominio, rut)` filtrando `anonimizado=False` y `fecha_ingreso >= now() - relativedelta(months=condominio.meses_retencion_datos)`.
    2. Añadir índice en `Visita(rut_documento, fecha_ingreso)` + `makemigrations`/`migrate`.
    3. Exponer `GET /conserjeria/api/visitante/?rut=<rut>` (`VisitanteLookupView`, `ConserjeMixin`, aislado a `request.condominio_activo`).
    4. En `visita_form.html`, autocompletar `nombre_visitante` (y `empresa_proveedora`/`especialidad` si vacíos) mostrando aviso `"Visitante frecuente (última visita: ...)"`, sin pisar valores ya ingresados ni pre-autorizaciones.
    5. Tests: match dentro de retención, exclusión fuera de plazo o anonimizadas, extracción desde QR y aislamiento entre condominios.
  - **Criterio de aceptación:** `makemigrations --check --dry-run`, `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(visits): autocomplete frequent visitor data by RUT/QR within retention window`

- [x] **7.18 Flujo Unificado de Residentes (Unidades = Alta, Usuarios = Equipo + Acceso Residentes)**
  - **Archivos:** `apps/accounts/{forms,views,urls}.py`, `apps/units/forms.py`, `templates/admin_edificio/{usuarios_list,usuario_form,residente_acceso_form}.html`, `templates/units/object_form.html`, `tests/{test_accounts_management,test_residente_account}.py`
  - **Decisiones confirmadas (Planificador ↔ Ejecutor):**
    1. **Flujo único:** `UsuarioMembresiaForm` y `MembresiaRolForm` quedan exclusivamente para `ADMIN`, `CONSERJE`, `COMITE` (sin `RESIDENTE` ni `residente_vincular`). Toda gestión de acceso/edición de residentes en `Usuarios` va a `ResidenteHabilitarAccesoView` (con `get_object_or_404(Residente, pk=..., unidad__torre__condominio=request.condominio_activo)`).
    2. **Check preseleccionado en creación:** En `ResidenteForm` (`Unidades`), `crear_acceso_portal` tiene `initial=True` al crear (`self.instance.pk is None`), y `initial=False` al editar un residente sin cuenta (para poder editar su teléfono sin fricción). Añadir pista `"Desmarca para alta rápida (solo teléfono)"`.
    3. **Tabla unificada (`filas`) y filtros en `UsuariosListView`:** Construir `filas` combinando `MembresiaCondominio` del condominio + `Residente` con `user__isnull=True` del condominio. Soportar `q` (también sobre `nombre_completo`, `telefono_principal`, `unidad__numero`, `unidad__torre__nombre`), `rol=RESIDENTE` (ambas fuentes) y `estado=sin_acceso` (además de `activo`/`inactivo`).
    4. **Habilitar acceso con `username` nuevo:** `ResidenteHabilitarAccesoView` exige `username` nuevo (rechaza duplicados) y en `transaction.atomic()` crea `User`, `MembresiaCondominio(rol=RESIDENTE, activo=True)`, vincula `residente.user` y registra `AuditLog`; si el residente ya tiene cuenta, permite editar sus datos y activar/desactivar su membresía `RESIDENTE`.
    5. **7.13 intacto:** `ResidenteDeleteView.form_valid` sigue desactivando la membresía al eliminar el último departamento.
  - **Criterio de aceptación:** `makemigrations --check --dry-run`, `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(accounts): unify resident creation in Unidades and resident access management in Usuarios`

- [x] **7.19 Mejora de Contraste Tipográfico en Modo Claro (WCAG AA)**
  - **Archivos:** `templates/{base.html,admin_edificio/*,units/*,conserjeria/*,comite/*,accounts/*}`, `apps/{accounts,units,visits,core}/forms.py`, `frontend/src/index.css`, `static/frontend/`
  - **Detalle:**
    1. En templates Django, reemplazar textos pálidos en claro (`text-slate-400` sin variante `dark:`) por `text-slate-600 dark:text-slate-400`, celdas/labels a `text-slate-700 dark:text-slate-300` y encabezados `thead` a `text-slate-600 dark:text-slate-300`, manteniendo intacta la apariencia del modo oscuro.
    2. En `INPUT_CLASSES` de `forms.py`, usar `placeholder-slate-500 dark:placeholder-slate-400`.
    3. En `frontend/src/index.css`, ajustar el color de texto secundario en modo claro a `#475569` y recompilar con `npm run build`.
    4. En `usuarios_list.html`, mostrar `—` en la columna Unidad para roles operativos (`ADMIN`, `CONSERJE`, `COMITE`) y el badge `Sin unidad` solo para `RESIDENTE` sin unidad.
  - **Criterio de aceptación:** `npm run build`, `python manage.py check` y `python manage.py test` (82 tests OK) pasan; verificación visual en Claro y Oscuro.
  - **Commit:** `fix(ui): improve light mode typography contrast and operational unit column`

- [x] **7.20 Mantenedor de Estacionamientos (Solo `ADMIN`)**
  - **Archivos:** `apps/parking/{models,forms,views,urls,admin,services}.py`, `apps/parking/migrations/0002_*.py`, `apps/visits/forms.py`, `templates/base.html`, `templates/admin_edificio/{configuracion,estacionamientos_list,estacionamiento_form,estacionamiento_confirm_delete}.html`, `tests/test_parking_management.py`
  - **Decisiones confirmadas (Planificador ↔ Ejecutor):**
    1. **Modelo `Estacionamiento`:** `condominio` (FK), `numero` (CharField 20), `ubicacion` (CharField 120), `bloqueado` (BooleanField default=False), `motivo` (CharField 255, blank=True). `UniqueConstraint(fields=['condominio','numero'], name='uniq_estacionamiento_condominio_numero')` + `verbose_name = "Espacio de estacionamiento"`.
    2. **Bloqueos aditivos documentados:** `capacidad_operativa()` descuenta tanto `BloqueoEstacionamiento(activo=True)` (conserjería) como `Estacionamiento.objects.filter(condominio=condominio, bloqueado=True).count()` (mantenedor ADMIN), documentando la semántica en `services.py` y `memory.md`.
    3. **Validación ligera en `VisitaForm`:** Si se ingresa `numero_box` y existe un `Estacionamiento(condominio=..., numero__iexact=numero_box, bloqueado=True)`, rechazar con mensaje claro indicando el motivo.
    4. **CRUD exclusivo `ADMIN` + `AuditLog`:** `/admin-edificio/estacionamientos/` con `RoleRequiredMixin(["ADMIN"])` + `TenantQuerySetMixin`, validando `motivo` obligatorio si `bloqueado=True` (y limpiándolo si `bloqueado=False`), registrando `ESTACIONAMIENTO_CREADO`/`ACTUALIZADO`/`ELIMINADO`.
    5. **`admin.py` + Navbar + Configuración:** Registrar los 3 modelos de parking en `apps/parking/admin.py`; añadir `Estacionamientos` en `base.html` (solo `ADMIN`, active-state cuidadoso en `url_name`) y enlaces rápidos en `configuracion.html`.
    6. **Tests:** `tests/test_parking_management.py` (CRUD ADMIN, unicidad, motivo obligatorio, impacto en `capacidad_operativa` y `/api/v1/parking/status/`, validación `numero_box` bloqueado, 404 anti-IDOR y 403 para CONSERJE/COMITE/RESIDENTE).
  - **Criterio de aceptación:** `makemigrations --check --dry-run`, `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(parking): add ADMIN-only parking space CRUD with maintenance block tracking`

- [x] **7.21 Inventario de estacionamientos como fuente de verdad de la capacidad**
  - **Archivos:** `apps/parking/{services,api_views}.py`, `apps/core/forms.py`, `templates/admin_edificio/configuracion.html`, `frontend/src/{App.jsx,components/ParkingStatsHeader.jsx}`, `frontend/src/components/MaintenanceModal.jsx` (eliminado), `tests/test_parking_management.py`
  - **Decisiones confirmadas:** (1) `capacidad_total()` deriva del `count()` de `Estacionamiento` cuando hay filas, con fallback a `Condominio.capacidad_estacionamientos_total` cuando no hay; (2) el campo `capacidad_estacionamientos_total` desaparece del formulario de Configuración; (3) los espacios bloqueados siguen contando en Totales y descontándose de Operativos/Libres; (4) se elimina el botón "Ajustar mantención" y el modal de la consola React (el bloqueo temporal se gestiona en el mantenedor).
  - **Criterio de aceptación:** `makemigrations --check`, `check` y `test` (96 tests) pasan al 100%; `npm run build` regenera el bundle.

- [x] **7.22 Asignación de box sin patente y confirmación de registro de visita**
  - **Archivos:** `apps/parking/models.py` + `migrations/0003_alter_estacionamientovisita_patente.py`, `apps/visits/views.py`, `frontend/src/components/ActiveVisitsTable.jsx`, `tests/test_visits_flow.py`
  - **Detalle:** (1) `EstacionamientoVisita.patente` pasa a `blank=True` para permitir reservar un box antes de conocer la patente; (2) `VisitaFormView.form_valid` crea la reserva si hay `patente` **o** `numero_box`, valida `cupos_libres` en ese caso y añade `messages.success("Visita de ... registrada · Box ...")`; (3) la tabla React muestra `Box <numero>` cuando no hay patente.
  - **Criterio de aceptación:** `check`, `makemigrations --check` y `test` (98 tests) pasan al 100%.

- [x] **7.23 Módulo de Trazabilidad e Historial de Visitas, Estacionamientos y Eventos (Solo `ADMIN`)**
  - **Archivos:** `apps/visits/services.py`, `apps/core/{views,urls}.py`, `templates/includes/audit_log_list.html`, `templates/comite/auditoria.html`, `templates/admin_edificio/{actividad_visitas,configuracion}.html`, `templates/base.html`, `tests/test_audit_history.py`
  - **Decisiones confirmadas (Planificador ↔ Ejecutor):**
    1. **Numeración y permisos:** Hito `7.23` exclusivo `ADMIN` en `/admin-edificio/actividad/` (`core:actividad_visitas`), manteniendo `/comite/` intacto para `COMITE` (`403` para `CONSERJE`/`COMITE`/`RESIDENTE` en la nueva vista, y `200` para `COMITE` en `/comite/`).
    2. **Helper único y filtro ORM de excesos:** Extraer `visita_excedida(visita, ahora=None)` en `apps/visits/services.py`; filtro `excedidos` en ORM con `Q(estacionamiento__tiempo_excedido=True) | Q(estacionamiento__hora_limite__lt=ahora, fecha_salida__isnull=True)`.
    3. **Cero N+1 + Ley 21.442:** `select_related("unidad__torre", "estacionamiento", "registrado_por")` + `Prefetch("unidad__residentes", queryset=Residente.objects.filter(activo=True), to_attr="residentes_activos")`. Incluir visitas `anonimizado=True` mostrando `"ANONIMIZADO"`.
    4. **Paginación separada y filtros robustos:** `?page=` para visitas y `?log_page=` para `AuditLog` preservando los filtros GET (`q`, `estacionamiento`, `tipo_visita`, `desde`, `hasta`, `accion_log`). Parsear `desde`/`hasta` con `strptime("%Y-%m-%d")` en `try/except` ignorando fechas inválidas.
    5. **Include compartido + Responsive + Claro/Oscuro:** Extraer `templates/includes/audit_log_list.html` (usado en `auditoria.html` y `actividad_visitas.html`), dropdown `accion_log` dinámico desde `AuditLog.objects.filter(condominio=...).values_list("accion", flat=True).distinct()`, tarjetas `md:hidden` + tabla `hidden md:block overflow-x-auto`, contraste WCAG AA y resaltado rojo en Claro/Oscuro.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(audit): add ADMIN-only responsive visit and parking activity log with overdue highlighting`

- [x] **7.24 Habilitar acceso de solo lectura al módulo de Actividad para rol `COMITE`**
  - **Archivos:** `apps/core/views.py`, `templates/base.html`, `templates/admin_edificio/actividad_visitas.html`, `templates/comite/auditoria.html`, `tests/test_audit_history.py`
  - **Detalle:**
    1. Ampliar `roles_permitidos = ["ADMIN", "COMITE"]` en `AdminActividadVisitasView` (manteniendo solo `GET`; `CONSERJE` y `RESIDENTE` siguen con `403`).
    2. Añadir enlace `Actividad` en el navbar de `COMITE` en `templates/base.html` y enlace directo desde `templates/comite/auditoria.html`.
    3. En `actividad_visitas.html`, apuntar `← Volver` a `core:auditoria` cuando el rol es `COMITE` y a `core:configuracion` cuando es `ADMIN`.
    4. Actualizar `tests/test_audit_history.py` (200 GET / 405 POST para `COMITE`, 403 para `CONSERJE`/`RESIDENTE`).
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(audit): grant read-only activity log access to COMITE role`

- [x] **7.26 Exportación a CSV de Actividad de Visitas (Solo `ADMIN` y `COMITE`, sin Bitácora)**
  - **Archivos:** `apps/core/{views,urls}.py`, `templates/admin_edificio/actividad_visitas.html`, `tests/test_audit_history.py`
  - **Detalle:**
    1. Extraer helper/método compartido de filtrado de visitas (`q`, `estacionamiento`, `tipo_visita`, `desde`, `hasta`, con `select_related` y `Prefetch` de residentes activos) reutilizado por `AdminActividadVisitasView` y `AdminActividadExportCSVView` (`/admin-edificio/actividad/exportar-csv/`).
    2. Permisos estrictos: `roles_permitidos = ["ADMIN", "COMITE"]`, aislado a `request.condominio_activo` (`403` para `CONSERJE` y `RESIDENTE`).
    3. Exportar **solo visitas y estacionamientos** (sin `AuditLog`) respetando los filtros GET activos (sin paginación), en **UTF-8 con BOM (`utf-8-sig`)** para Excel, sanitizando valores contra CSV Injection (`=`, `+`, `-`, `@`) y registrando `EXPORTACION_CSV_ACTIVIDAD` en `AuditLog`.
    4. Añadir botón **`Exportar CSV`** en `actividad_visitas.html` pasando el querystring de filtros actual, compatible con Claro/Oscuro y responsive.
    5. Tests en `tests/test_audit_history.py`: `text/csv`, BOM UTF-8, respeto a filtros (`desde`/`hasta`, `excedidos`, `q`), exclusión de `AuditLog`, sanitización de fórmulas, anti-IDOR y `403` para `CONSERJE`/`RESIDENTE`.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(audit): add filtered CSV export for visit and parking activity`

- [x] **7.27 Autocompletado de Patente de Visitante Frecuente y Descarte (`×`)**
  - **Archivos:** `apps/parking/models.py`, `apps/parking/migrations/0004_*.py`, `apps/visits/{services,views,urls}.py`, `templates/conserjeria/visita_form.html`, `tests/test_visits_flow.py`
  - **Detalle:**
    1. Añadir `oculta_sugerencia = models.BooleanField(default=False)` a `EstacionamientoVisita` + migración `parking/0004_*`.
    2. Añadir `patentes_recientes(condominio, rut)` en `apps/visits/services.py` (dentro de `meses_retencion_datos`, `anonimizado=False`, `oculta_sugerencia=False`) y exponer `patentes` / `patente_reciente` en `VisitanteLookupView`.
    3. Crear `DescartarPatenteView` (`POST /conserjeria/api/visitante/patente-descartar/`, `ConserjeMixin`, CSRF, aislado a `condominio_activo`) que marca `oculta_sugerencia=True` sin borrar registros históricos y registra `PATENTE_SUGERENCIA_DESCARTADA` en `AuditLog`.
    4. En `visita_form.html`, autocompletar `#id_patente` con la patente reciente (permitiendo editar/cambiar libremente o limpiar), mostrar chips `[PATENTE] [×]` compatibles con Claro/Oscuro, y consultar también `consultarVisitante` cuando exista pre-autorización.
    5. Tests en `tests/test_visits_flow.py`: sugerencia de patente, descarte (`×`) sin borrar historial, reingreso de nueva patente y aislamiento anti-IDOR.
  - **Criterio de aceptación:** `makemigrations --check --dry-run`, `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(visits): autocomplete frequent visitor plates with discard option`

- [x] **7.28 Mantenedor SaaS de Condominios (Solo Superusuario `is_superuser`)**
  - **Archivos:** `apps/core/{mixins,middleware,forms,views,urls}.py`, `apps/accounts/views.py`, `templates/base.html`, `templates/accounts/select_condominio.html`, `templates/plataforma/{condominios_list,condominio_form,condominio_toggle_confirm}.html`, `tests/test_condominio_platform.py`
  - **Decisiones confirmadas (Planificador ↔ Ejecutor):**
    1. **Eximir `is_superuser` con 0 membresías:** En `login_view` y `select_condominio`, si `user.is_superuser` tiene 0 membresías activas no hacer `logout()`, sino permitirle llegar a `select_condominio` (con estado vacío + botón `"Gestionar condominios"`) o directo a `/plataforma/condominios/`.
    2. **Aislamiento de condominios inactivos:** Añadir `condominio__activo=True` en `CondominioContextMiddleware` (limpiando `session.pop('condominio_id', None)` defensivamente si deja de ser válido) y en `_membresias_activas`.
    3. **`SuperuserRequiredMixin`:** Añadir en `apps/core/mixins.py` (`LoginRequiredMixin` + `403` para cualquier usuario que no sea `is_superuser`, incluido un `ADMIN` de edificio).
    4. **CRUD `/plataforma/condominios/` (`templates/plataforma/`):** Form con `nombre`, `direccion`, `meses_retencion_datos` (sin `capacidad_estacionamientos_total`, respetando Hito 7.21) y validación `clean_nombre` (`iexact`, excluyendo `self.instance.pk`). Al crear, en `transaction.atomic()` crear `MembresiaCondominio(user=request.user, condominio=nuevo, rol=ADMIN, activo=True)` + `AuditLog`. Baja lógica (`activo=False`) y reactivación con `messages.success()` y `session.pop("condominio_id", None)` si se dio de baja el activo.
    5. **Navbar + Responsive + Claro/Oscuro:** En `base.html`, enlace `Condominios` bajo `{% if request.user.is_superuser %}` **fuera** de `{% if request.membresia_activa %}` (desktop y panel móvil). Tarjetas `md:hidden` + tabla `hidden md:block`, filtros `q`/`estado`, contraste WCAG AA en Claro/Oscuro y `← Volver`.
    6. **Tests (`tests/test_condominio_platform.py`):** Superuser 200 vs `ADMIN` de edificio 403; alta crea membresía `ADMIN`; baja lógica (`activo=False`) limpia sesión y bloquea acceso a sus miembros; reactivación; flujo superuser con 0 condominios; validación nombre duplicado.
  - **Criterio de aceptación:** `python manage.py check` y `python manage.py test` pasan al 100%.
  - **Commit:** `feat(core): add superuser-only Condominio platform manager with soft deactivation`

## Hito 8: Despliegue en Producción (`umbral.soldevai.com` — VPS Hostinger + HTTPS)
- [x] **8.1 `Dockerfile` multi-stage (Frontend React/Vite + Backend Django/Gunicorn)**
  - **Archivos:** `Dockerfile`, `.dockerignore`
  - **Detalle:** Añadida etapa `node:20-alpine` para compilar `frontend/` (`npm ci && npm run build`) hacia `/build/static/frontend` y copiar el bundle compilado en la imagen `python:3.12-slim` (eliminando la dependencia de Node.js en el VPS).
  - **Criterio de aceptación:** `docker compose -f docker-compose.yml config` válido.
  - **Commit:** `chore(docker): add multi-stage frontend build to Dockerfile`

- [x] **8.2 Configurar Nginx, `.env.example` y docs para `umbral.soldevai.com`**
  - **Archivos:** `docker-compose.yml`, `docker/nginx/default.conf`, `.env.example`, `README.md`, `memory.md`
  - **Detalle:** Nginx de Docker expuesto únicamente en `127.0.0.1:${MIUMBRAL_PORT:-8020}:80` (sin ocupar 80/443 del VPS); `server_name umbral.soldevai.com` preservando `X-Forwarded-Proto`; documentado en `.env.example` y `README.md`.
  - **Criterio de aceptación:** `docker compose -f docker-compose.yml config` OK, `python manage.py test` (123 tests) pasando y cambios subidos a `origin/master`.
  - **Commit:** `chore(deploy): configure nginx and docs for umbral.soldevai.com`

- [x] **8.3 Registro DNS `A` para `umbral.soldevai.com` en Hostinger**
  - **Detalle:** Creado registro `A` `umbral` → `2.57.91.91` (TTL 300) vía Hostinger DNS API, manteniendo intactos `@` (`2.57.91.91`) y `www` (`CNAME soldevai.com.`).
  - **Criterio de aceptación:** Verificado con `DNS_getDNSRecordsV1`.

- [x] **8.4 Despliegue en VPS, SSL Let's Encrypt y Verificación PFM**
  - **Detalle:** Desplegado en `/opt/miumbral` (`89.117.32.46`) con `.env` (`DEBUG=False`, `MIUMBRAL_BIND=172.18.0.1`, `MIUMBRAL_PORT=8020`, `ALLOWED_HOSTS=umbral.soldevai.com`), `docker compose -f docker-compose.yml up -d --build`, `seed_demo_data` y ruta dinámica en `/etc/easypanel/traefik/config/miumbral.yaml` con `certResolver: letsencrypt` (sin afectar ningún otro servicio).
  - **Criterio de aceptación:** `https://umbral.soldevai.com/login/` responde `HTTP/2 200` con SSL válido y cabeceras HSTS/Secure.

- [x] **7.25 Eliminar vista redundante de Auditoría (unificar en Actividad)**
  - **Archivos:** `apps/core/{views,urls}.py`, `apps/accounts/views.py`, `templates/base.html`, `templates/admin_edificio/actividad_visitas.html`, `templates/comite/auditoria.html` (eliminado), `tests/test_audit_history.py`, `README.md`, `spec.md`
  - **Detalle:** Se elimina `ComiteAuditoriaView` y la URL `/comite/` (`core:auditoria`) por ser redundante con `AdminActividadVisitasView`. `ROL_DASHBOARD_URLS[COMITE]` pasa a `core:actividad_visitas`. Las métricas "Visitas activas" y "Visitas hoy" se migran como cabecera resumen de `actividad_visitas.html`. El botón "← Volver" se muestra solo para `ADMIN` (para `COMITE`, Actividad es su landing). Navbar de `COMITE` queda con un único enlace "Actividad".
  - **Criterio de aceptación:** `check`, `makemigrations --check` y `test` (107 tests) pasan al 100%.

- [x] **7.29 Exigir patente obligatoria al asignar estacionamiento por box**
  - **Archivos:** `apps/visits/forms.py`, `tests/test_visits_flow.py`
  - **Detalle:** En `VisitaForm.clean()`, si hay `numero_box` pero `patente` vacía, `add_error("patente", "Debes ingresar la patente del vehículo para asignar un estacionamiento.")`. Las visitas peatonales (sin patente ni box) y las vehiculares con patente siguen igual. `VisitaFormView` mantiene `asignar_estacionamiento = bool(patente or numero_box)` (defensivo, garantizado por `clean()`). Tests: box sin patente rechazado (200, sin `EstacionamientoVisita`), patente sin box sigue asignando, y mensaje de confirmación con patente+box.
  - **Criterio de aceptación:** `check`, `makemigrations --check` y `test` (123 tests) pasan al 100%.
