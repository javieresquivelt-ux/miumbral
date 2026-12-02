# Bitácora Técnica y Memoria de Desarrollo (`memory.md`) — MiUmbral

> Este archivo registra decisiones de arquitectura, medidas de seguridad, errores resueltos y uso de herramientas de IA durante el ciclo **HARNESS**, sirviendo como insumo directo para la Memoria PDF del PFM (Conquer Blocks).

---

## 1. Registro de Decisiones de Arquitectura

### [Fase ANALIZAR / PLANIFICAR] — 2026-12-02
- **Arquitectura Híbrida (Django Templates + React/Vite + DRF):**
  - Se eligió Django 5 + Templates + Tailwind CSS para autenticación, selector multi-comunidad, mantenedores y auditoría por su rapidez de desarrollo, seguridad CSRF nativa y claridad en la defensa.
  - Se reservó **React 18+ (Vite)** específicamente para la **Consola de Conserjería en Tiempo Real (Estacionamientos 4h y Visitas Activas)** consumiendo endpoints propios en **DRF** (`/api/v1/`), cumpliendo el requisito PFM de integración React con datos reales sin sobrecomplejizar todo el proyecto como SPA.
- **Aislamiento Lógico Multi-Comunidad (`condominio_id`):**
  - Se optó por base de datos compartida en PostgreSQL 16 con aislamiento lógico mediante `CondominioContextMiddleware` y `TenantQuerySetMixin`, en lugar de múltiples esquemas o bases por cliente, reduciendo complejidad operativa en el VPS y facilitando la demostración de seguridad anti-IDOR en la defensa.
- **Sin dependencias innecesarias:**
  - Se descartaron Celery/Redis en favor de `cron` + Django Management Command (`purge_expired_visits`) para la anonimización exigida por la Ley N° 21.442.

### [Post-Cierre — UX — 2026-12-02]
- **Raíz `/` funcional:** el placeholder "MiUmbral — en construcción" en `/` se reemplazó por `home_view` (redirige a `/login/`, selector de comunidad o dashboard según rol). Se expuso `url_por_rol` (antes `_url_por_rol`) para reutilizarla entre login, selector y home.
- **Navegación por rol en `base.html`:** el layout no tenía menú, lo que impedía navegar entre módulos tras el login. Se añadió un navbar condicionado a `request.membresia_activa.rol`, con enlaces por rol, indicador de condominio/rol actual, "Cambiar comunidad" (si `request.user.membresias.count > 1`) y logout vía POST (LogoutView de Django 5 exige POST).
- **Rediseño UI/UX (Hito 7.3):** sistema visual SaaS con identidad de marca (`logo-mark.svg` degradado `#0EA5E9→#10B981` como favicon y navbar, wordmark `Mi`+`Umbral`). Paleta Sky/Emerald/Slate, tarjetas `rounded-2xl` con sombra suave, navbar con estado activo vía `request.resolver_match.url_name` y botón rápido "+ Nueva visita (F2)" esmeralda. Login en split-screen (panel Slate con propuesta de valor + tarjeta de acceso) y selector de comunidad con tarjetas. Consola React con KPIs + iconos SVG + barra de progreso de ocupación, buscador con lupa, chips legibles de autorización, patente en `font-mono` y modal con `backdrop-blur`. Inputs unificados con focus ring Sky/Emerald en todos los forms (`INPUT_CLASSES`).
- **Mantenedor de usuarios/roles (Hito 7.4):** gestión de `MembresiaCondominio` aislada a `request.condominio_activo` (solo `ADMIN`) en `/admin-edificio/usuarios/`. Crear usuario nuevo (username/first/last/email/password) o vincular uno existente por username/email con rol; editar rol/activo con `get_object_or_404(..., condominio=...)`. Auto-protección: el `ADMIN` no puede desactivarse ni quitarse su propio rol `ADMIN` (el rol original se captura en `get_object` antes de que `construct_instance` lo pise en `form.instance`). Auditoría `USUARIO_MEMBRESIA_CREADA`/`MEMBRESIA_ACTUALIZADA`. `AuditLog` registrado en Django admin como solo lectura (sin add/delete).
- **Navegación retroceso (Hito 7.5):** botón "← Volver" con `data-back-url` en sub-vistas y formularios; `Alt+ArrowLeft` navega a esa URL, y `Esc` (sin modal abierto y sin foco en input/select/textarea) también vuelve. Los atajos F2/F3/F4/Alt+P siguen acotados a `data-shortcuts="conserjeria"`.
- **Full responsive (Hito 7.6):** breakpoint único `md`=768px. Navbar móvil con menú hamburguesa (`mobile-menu.js`, `aria-expanded`/`aria-controls`, cierra por Esc con `stopImmediatePropagation()` para no colisionar con `keyboard-shortcuts.js`, por click fuera/enlace) y CTA compacto "+ Nueva visita" visible en móvil para ADMIN/CONSERJE. Consola React autocontenida: `.visits-cards` (<768px, tarjetas apiladas) vs `.visits-table` (>=768px) con media queries en `index.css` (sin Tailwind en JSX). Templates Django: `usuarios_list` con `overflow-x-auto`+`min-w-[640px]`, `unidades_list`/`residente_portal` con `flex-col sm:flex-row`/`flex-wrap`, `auditoria` `grid-cols-1 sm:grid-cols-2`, `login` `p-4 sm:p-6`.
- **Checklist visual responsive (manual, sin tests de navegador):** verificado sin desborde horizontal en 360px / 768px / 1280px, en Claro y Oscuro, para login, navbar, consola (tarjetas móvil + tabla desktop), visita_form, unidades, usuarios, auditoría y portal residente.
- **Aislamiento del campo `user` en `ResidenteForm` (Hito 7.8):** el selector de cuenta de acceso listaba usuarios de cualquier condominio (fuga anti-IDOR). Se filtró por `membresias__condominio=condominio + activo + rol=RESIDENTE` con `.distinct()`, uniendo `pk=self.instance.user_id` en edición (con `Q(...)` para evitar el `TypeError` de combinar querysets `distinct`). Etiqueta `"Cuenta de acceso (Portal Residente)"`, `help_text` y `empty_label="Sin cuenta (solo teléfono para conserjería)"`. Preselección solo si existe exactamente 1 candidato RESIDENTE (0 o >1 → vacío).
- **Alta opcional de cuenta Portal desde `ResidenteForm` (Hito 7.9):** checkbox `crear_acceso_portal` (default desactivado) + campos `nuevo_username`/`nuevo_email`/`nueva_password` solo cuando el residente no tiene `user` vinculado. `clean()` exige username/password, valida que el username no exista y que no se seleccione a la vez una cuenta en el dropdown. En `form_valid` (mixin `ResidenteFormValidMixin` en `units/views.py`), dentro de `transaction.atomic()`, se crea el `User` (first/last derivados de `nombre_completo.split(None,1)`), la `MembresiaCondominio` (rol RESIDENTE, condominio activo) y se vincula `form.instance.user`, registrando `USUARIO_MEMBRESIA_CREADA` en `AuditLog`. La UI colapsa/expande el bloque con un script inline en `object_form.html` y limpia `#id_user` al marcar el check.
- **Errores de validación accesibles (Hito 7.10):** causa raíz: `{{ field.errors }}` renderiza `<ul class="errorlist">`, y al ir dentro de `<p>` el navegador cerraba el `<p>`, perdiendo color/contraste en dark mode. Se añadieron estilos globales `.errorlist` y `.field-error input/select/textarea` (borde rojo `#ef4444` + ring) en `base.html`, un bloque de `messages` (success/error/warning/info) en `<main>`, y un include reutilizable `templates/includes/field_errors.html` (icono SVG + `role="alert"`) usado en `visita_form`, `object_form`, `usuario_form`, `configuracion`, `residente_portal` (reemplazó `pre_form.as_p`) y `login`. Banner superior rojo cuando hay `form.errors`/`non_field_errors`. Test en `test_visits_flow` verifica `role="alert"`, `field-error` y ausencia de `<ul class="errorlist">`.
- **Exclusión de cuentas ya asignadas y anti-autofill (Hito 7.11):** `_usuarios_residentes` ahora excluye usuarios que ya tienen un `Residente` vinculado en el condominio (`usuarios_asignados` por `unidad__torre__condominio` + `user__isnull=False`, aplicando `& ~Q(pk__in=...)` para evitar joins negativos con NULL) y mantiene `Q(pk=instance.user_id)` en edición. Se eliminó `_preseleccionar_residente` (siempre inicia en el `empty_label`). `nueva_password` usa `autocomplete="new-password"` y `object_form.html` añade `autocomplete="off"` al `<form>` para evitar que el navegador rellene `telefono_secundario` con "admin".
- **Ocultar selector de cuenta sin cuentas libres (Hito 7.12):** en `ResidenteForm.__init__`, si el queryset de `user` queda vacío (y no hay `user_id` previo), se elimina el campo con `del self.fields["user"]`; el `label`/`help_text`/`empty_label` se aplican solo si `"user" in self.fields`. El script de `object_form.html` ya protegía `#id_user` con `if (userSelect)`.
- **Desactivación de membresía al borrar el último depto (Hito 7.13):** `ResidenteDeleteView.form_valid` captura `user`/`condominio` antes de `super()`, y tras eliminar, si no quedan `Residente` activos del usuario en el condominio, desactiva su `MembresiaCondominio` (`rol=RESIDENTE`) con `.update(activo=False)` y registra `MEMBRESIA_DESACTIVADA` (el `User` se conserva por trazabilidad Ley 21.442).
- **Filtros de usuarios (Hito 7.14):** `UsuariosListView.get_queryset` mantiene el aislamiento por `condominio_activo` y aplica filtros GET opcionales `q` (icontains sobre username/email/first/last con `Q(...)`), `rol` y `estado`; `get_context_data` expone `q`/`rol_actual`/`estado_actual`/`roles`. Barra de búsqueda con lupa + selectores Rol/Estado con `onchange=submit` y botón `Limpiar` condicional en `usuarios_list.html`.
- **Vinculación Residente ↔ Usuario desde Usuarios (Hito 7.15):** `UsuarioMembresiaForm` y `MembresiaRolForm` aceptan `condominio=None` y añaden `residente_vincular` (`ModelChoiceField` de `Residente` sin cuenta del condominio; en edición también el residente ya vinculado al usuario, preseleccionado). `label_from_instance` muestra `"Nombre — TORRE - Unidad"`. Al guardar (rol RESIDENTE) se vincula/desvincula en `transaction.atomic()` con `AuditLog` `RESIDENTE_VINCULADO`; el campo se muestra solo cuando `#id_rol == 'RESIDENTE'` (script en `usuario_form.html`). `UsuariosListView` usa `Prefetch("user__residentes", to_attr="residentes_condominio")` y muestra columna **Unidad** (o badge ámbar `Sin unidad`).
- **Detección en vivo de pre-autorizaciones (Hito 7.16):** helper `preautorizacion_vigente(unidad, rut)` en `apps/visits/services.py` (normaliza con `formatear_rut`, filtra `fecha_programada=hoy` + `utilizada=False`), reutilizado en `VisitaFormView.form_valid` y en el lookup. `ResidentesUnidadView` añade `pre_autorizaciones`; nuevo endpoint `GET /conserjeria/api/unidad/<id>/preautorizacion/?rut=` (anti-IDOR vía `get_object_or_404(Unidad, torre__condominio=...)`). En `visita_form.html`: panel con "Pre-autorizaciones de hoy" + botón "Usar" (RUT+Nombre+`PRE_AUTORIZADO`+banner) y validación en vivo del RUT con debounce 300ms/blur que fija `PRE_AUTORIZADO` solo si está vacío o `PENDIENTE`.

---

## 2. Medidas de Seguridad Implementadas

### [Hito 2 — 2026-12-02]
- **Aislamiento multi-comunidad (anti-IDOR):** `CondominioContextMiddleware` inyecta `request.condominio_activo`/`membresia_activa` validando la membresía activa en sesión; `TenantQuerySetMixin` fuerza `.filter(condominio=...)` (o `.none()` sin contexto); `RoleRequiredMixin` bloquea con `403` roles no permitidos. Cubierto por 10 tests unitarios en `tests/test_tenant_isolation.py`.
- **`AuditLog` inmutable:** `save()` y `delete()` lanzan `ValueError` si se intenta modificar/eliminar un evento existente (trazabilidad Ley 21.442).
- **Autenticación con RBAC:** login único en `/login/` con asignación de `condominio_id` en sesión y selector de comunidad para multi-membresía.

### [Hito 3 — 2026-12-02]
- **RBAC aplicado a vistas de dominio:** CRUD de unidades (`rol ADMIN`), conserjería (`ADMIN`/`CONSERJE`), comité (`COMITE`, solo lectura) y portal residente (`RESIDENTE`, filtrado por su propia unidad). Aislamiento por `condominio_activo` en querysets y en el endpoint JSON de validación telefónica (`get_object_or_404` con `torre__condominio=...`).
- **Consumo de `PreAutorizacion`:** al registrar visita se detecta pre-autorización vigente (misma unidad + RUT + `fecha_programada==hoy`, `utilizada=False`) y se marca `estado=PRE_AUTORIZADO`, `es_programada=True`, `utilizada=True` + `AuditLog`.

### [Hito 4 — 2026-12-02]
- **Control de estacionamientos (4h):** `EstacionamientoVisita` (OneToOne a `Visita`, `hora_limite = hora_inicio + 4h`) y `BloqueoEstacionamiento` con servicio de capacidad (`capacidad_operativa = total − bloqueados_activos`, `cupos_libres = max(0, operativa − ocupados)`). La validación `cupos_libres > 0` se integra en `VisitaFormView` (campos opcionales `patente`/`numero_box`).
- **API DRF con RBAC y aislamiento:** permisos `IsConserje` (ADMIN/CONSERJE, escritura) e `IsOperativoRead` (ADMIN/CONSERJE/COMITE, lectura) en `apps/core/permissions.py`; aislamiento multi-condominio vía `get_object_or_404(..., condominio=request.condominio_activo)` (DRF mapea `Http404` → 404 JSON). Checkout unificado (peatonal/técnica/vehicular) que libera el estacionamiento y marca `tiempo_excedido` si `ahora > hora_limite`.
- **Consola React + Vite:** `frontend/` compila a `static/frontend/parking-console.{js,css}` con nombres determinísticos; `fetch` con `credentials: 'same-origin'` y `X-CSRFToken` desde cookie `csrftoken`. El bundle NO se versiona (`.gitignore` excluye `static/frontend/`); se genera en el deploy (Hito 6.2) con `npm run build`.

### [Hito 5 — 2026-12-02]
- **Atajos keyboard-first:** `static/js/keyboard-shortcuts.js` activa F2/Alt+N (nueva visita), F3/Alt+T (visita técnica vía `?tipo=TECNICA`), F4/Alt+S (consola), Alt+P (estacionamientos) y Esc (evento `miumbral:esc` que cierra el modal de mantención). Solo operan en vistas con `data-shortcuts="conserjeria"` y usan `preventDefault()`.
- **Cumplimiento Ley 21.442:** `purge_expired_visits` anonimiza nombre/RUT/patente de visitas con `fecha_ingreso < now − meses_retencion_datos`, marca `anonimizado=True` y registra `PURGA_ANONIMIZACION` en `AuditLog` (idempotente por el filtro `anonimizado=False`).
- **`seed_demo_data` completo:** añade torres/unidades/residentes, visitas normal/técnica/en regla/próxima a vencer/excedida (con `EstacionamientoVisita`) y 1 bloqueo; visitas/bloqueos se crean solo si no existen (idempotente).

### [Hito 6 — Cierre — 2026-12-02]
- **Verificación final de regresión:** `python manage.py test` → **39 tests OK**; `python manage.py check` sin issues; `makemigrations --check --dry-run` sin cambios.
- **Chequeo de seguridad:** sin `.env` ni secretos versionados (solo `.env.example`); `DEBUG=False` en `prod.py`; `SECRET_KEY` exigida por entorno; `CSRF_COOKIE_HTTPONLY=False` (solo para React); sin CORS (frontend same-origin).
- **Despliegue producción:** `docker-compose.override.yml` (solo dev, expone `db` en `5434`) separado del `docker-compose.yml` base; `docker/entrypoint.sh` ejecuta `migrate` + `collectstatic` al arrancar; `static/frontend` se incluye en la imagen (se retiró de `.dockerignore`) porque se compila con `npm run build` antes del build de Docker; `nginx/default.conf` con bloque HTTPS listo para Let's Encrypt (ACME webroot en `./certbot/www`).
- **Documentación PFM:** `README.md` completado (estructura, credenciales por rol, instalación, tests, API, checklist de despliegue HTTPS y guía de demo reproducible de 5 minutos).

---

## 3. Errores Relevantes y Resoluciones

### [Hito 1 — 2026-12-02]
- **`python manage.py check` falla en 1.2 con `AUTH_USER_MODEL` (esperado):** Al configurar `AUTH_USER_MODEL = 'accounts.User'` antes de definir el modelo (Hito 2), `django.setup()` lanza `ImproperlyConfigured` durante el autodiscover de admin. Es el comportamiento previsto por el plan (criterio 1.2 difiere `check` al cierre de 2.2); se verificó que el scaffolding compila sin errores de sintaxis (`python -m compileall config apps` OK).
- **Tailwind en desarrollo vía CDN:** `base.html` usa el CDN de Tailwind con `darkMode: 'class'` como soporte temporal; se reemplazará por CSS compilado en `static/css/tailwind.css` en el Hito 5/producción (evita dependencia de red y mejora rendimiento).

### [Hito 2 — 2026-12-02]
- **Secuencia de migraciones `core`/`accounts`:** `AuditLog.usuario` (FK a `settings.AUTH_USER_MODEL`) impide ejecutar `makemigrations`/`migrate` de `core` antes de definir `accounts.User`; cualquier comando de `manage.py` fallaba con `ImproperlyConfigured`. Resolución: generar las migraciones de ambas apps juntas (`makemigrations core accounts`). Django dividió `accounts` en `0001_initial` + `0002_initial` por la dependencia circular con `core.Condominio` (comportamiento normal).
- **PostgreSQL local en puerto alternativo:** el puerto `5432` del host ya estaba ocupado por otro contenedor (`fobandor_postgres`). Se mapeó `db` al host en `5434:5432` y se fijó `POSTGRES_HOST=localhost` / `POSTGRES_PORT=5434` en `.env` local para poder ejecutar `manage.py` fuera de Docker.

### [Hito 3 — 2026-12-02]
- **`CreateView.form_valid` y `get_success_url()`:** al sobreescribir `form_valid` sin asignar `self.object`, `get_success_url()` fallaba (`self.object` era `None`). Resolución: asignar `self.object = form.save()` antes de redirigir.
- **Separación `units/views.py` (CRUD) vs `units/portal_views.py` (portal):** el portal residente importa modelos de `apps.visits`; para no romper el commit progresivo de 3.1 (que no debe depender de visits), el portal se aisló en un módulo y namespace propios (`residente:portal`).
- **Namespaces de URL por rol:** se definieron `core:configuracion` (ADMIN), `conserjeria:visita_form` (CONSERJE), `core:auditoria` (COMITE) y `residente:portal` (RESIDENTE), alineando `ROL_DASHBOARD_URLS` de `apps/accounts/views.py`.
- **Estacionamiento diferido:** el registro de visitas de 3.2 no incluye asignación de estacionamiento; se integra en 4.1 (según nota de `task.md`).

### [Hito 4 — 2026-12-02]
- **`get_object_or_404` en DRF:** funciona como aislamiento (404 JSON) porque DRF convierte `Http404`/`PermissionDenied` en `Response`; no fue necesario `TenantQuerySetMixin` en APIViews.
- **Nombres determinísticos de Vite:** `entryFileNames: 'parking-console.js'` y `assetFileNames` para CSS evitan depender del `manifest` de Vite; `templates/conserjeria/consola.html` carga el bundle con `{% static %}`.

### [Hito 6 — Cierre — 2026-12-02]
- **Separación dev/prod en Docker Compose:** el puerto de `db` (5434) se movió a `docker-compose.override.yml` para no exponer puertos de desarrollo en producción; en el VPS se usa `docker compose -f docker-compose.yml up -d` (el override NO se despliega).

### [Post-Cierre — UX — 2026-12-02]
- **`/` mostraba un placeholder tras el login:** detectado en prueba manual. La raíz devolvía "MiUmbral — en construcción" y, al entrar, no había enlaces para navegar al resto de módulos. Resolución en dos commits: `home_view` en `accounts/views.py` (redirección por sesión/rol) y navbar por rol en `base.html`.
- **`FieldError: Cannot resolve keyword 'condominio'` al eliminar/editar Unidad o Residente:** detectado en prueba manual (`/unidades/unidades/6/eliminar/`). `UnidadUpdateView`/`UnidadDeleteView` y `ResidenteUpdateView`/`ResidenteDeleteView` heredaban `TenantQuerySetMixin` con `tenant_lookup = 'condominio'` por defecto. Resolución (`24f0d13`): asignar `tenant_lookup = 'torre__condominio'` y `'unidad__torre__condominio'` respectivamente.

---

## 4. Registro de Uso de Herramientas de IA (Obligatorio PFM)
- **Flujo Multi-Modelo Definido:**
  - **Modelo Planificador / Arquitecto:** Antigravity (Gemini 4) — análisis de requerimientos, diseño de arquitectura, contratos API, modelo de datos y plan maestro HARNESS (`spec.md`, `agent.md`, `task.md`).
  - **Modelo Ejecutor / Coder:** OpenCode (DeepSeek) — implementación tarea por tarea de `task.md`, pruebas y commits progresivos.
- **Fase Planificación:** Asistencia de Antigravity (Gemini 4) para estructurar `spec.md`, `agent.md`, `task.md` y validar alineación con el objetivo comercial (Condominio Parque Gambino / `miumbral.cl`) y la rúbrica de Conquer Blocks (`Guia_PFM_FullStack_v2.pdf`, `modelodatos.txt`).
- **Revisión Cruzada Planificador ↔ Ejecutor:** El modelo ejecutor (OpenCode / DeepSeek) auditó el plan inicial proponiendo 10 mejoras (dependencias explícitas 3.2→4.1, migraciones por tarea, `seed_demo_data` temprano, tests distribuidos por hito, checkout unificado peatonal/vehicular, consumo de `PreAutorizacion`, Tailwind/tema desde Hito 1, tarea explícita de deploy HTTPS, guía de demo reproducible). Todas fueron evaluadas y aceptadas por el Planificador en `spec.md` y `task.md` v2.
