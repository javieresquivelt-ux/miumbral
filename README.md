# MiUmbral (`miumbral.cl`)

Plataforma web **multi-comunidad** para control de acceso peatonal, técnico y de estacionamientos de visita en condominios organizados en Chile (caso piloto: **Condominio Parque Gambino, Santiago de Chile**), diseñada bajo cumplimiento de la **Ley N° 21.442 de Copropiedad Inmobiliaria** y desarrollada como **Proyecto Final de Máster (PFM) — Full Stack (Conquer Blocks)**.

---

## 1. Objetivos del Proyecto

- **Objetivo Real:** Reemplazar el cuaderno físico de conserjería por una herramienta *keyboard-first* con validación matemática de RUT chileno (Módulo 11), validación telefónica cruzada con residentes y control en tiempo real del límite de **4 horas** en estacionamientos de visita.
- **Arquitectura Multi-Comunidad:** Acceso desde URL única (`/login/`) con aislamiento lógico por `condominio_id` (`CondominioContextMiddleware` + `TenantQuerySetMixin`) y 4 roles (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`).
- **Objetivo Académico (PFM):** Backend sólido en Django 5 + API REST en DRF + consola interactiva en React (Vite) consumiendo datos reales en producción HTTPS, con tests automatizados y trazabilidad completa.

---

## 2. Arquitectura del Sistema

```mermaid
flowchart LR
    subgraph Cliente["Navegador Web (miumbral.cl)"]
        HTML["Django Templates + Tailwind CSS\n(Auth, Mantenedores, Auditoría, Modo Claro/Oscuro)"]
        REACT["React 18 + Vite\n(Consola Tiempo Real Parking 4h)"]
    end

    subgraph Servidor["Docker Compose + Nginx HTTPS (VPS Hostinger)"]
        DJANGO["Django 5.x\n(RBAC, Contexto Condominio, Validación RUT)"]
        DRF["Django REST Framework\n(/api/v1/parking/ & /api/v1/visits/)"]
        CRON["Management Commands\n(purge_expired_visits / seed_demo_data)"]
    end

    DB[("PostgreSQL 16\nAislamiento por condominio_id")]

    HTML <-->|HTTP / Formularios CSRF| DJANGO
    REACT <-->|JSON / Fetch + X-CSRFToken| DRF
    DJANGO <--> ORM["Django ORM + TenantQuerySetMixin"] <--> DB
    DRF <--> ORM
    CRON --> ORM
```

### Stack Tecnológico

| Capa | Tecnología |
| :--- | :--- |
| Backend | Python 3.12 / Django 5.2 |
| API REST | Django REST Framework 3.18 |
| Frontend core | Django Templates + Tailwind CSS |
| Frontend interactivo | React 18 + Vite 5 |
| Base de datos | PostgreSQL 16 |
| Tareas programadas | Django Management Commands + `cron` |
| Contenedores/Proxy | Docker, Docker Compose, Gunicorn, Nginx |

> Restricción de stack: no se usan HTMX, Alpine.js, Celery ni Redis.

> **Capacidad de estacionamientos:** el **mantenedor de estacionamientos es la fuente de verdad**: `capacidad_total` es el número de espacios registrados (si no hay ninguno, se usa el valor histórico de `Condominio.capacidad_estacionamientos_total` como fallback, ya expuesto en la configuración). La consola React lee `capacidad_total`, `capacidad_operativa` y `cupos_libres` de la API. De la capacidad se descuentan de forma **aditiva** los espacios `Estacionamiento.bloqueado=True` (bloqueo estructural por espacio) y la suma de `BloqueoEstacionamiento` activos (bloqueo temporal de conserjería). Los espacios bloqueados cuentan en **Totales** y se descuentan de **Operativos/Libres**. Ambos mecanismos no deben solaparse sobre el mismo espacio físico.

---

## 3. Modelo Entidad-Relación (ERD)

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

---

## 4. Estructura de Archivos

```
miumbral/
├── .env.example                 # Variables de entorno (plantilla, sin secretos)
├── .gitignore                   # Excluye .env, node_modules, static/frontend, etc.
├── .dockerignore
├── README.md / spec.md / agent.md / task.md / memory.md
├── manage.py
├── requirements.txt             # Dependencias pineadas
├── Dockerfile                   # Imagen Python 3.12 + Gunicorn + entrypoint
├── docker-compose.yml           # Stack de producción (db, web, nginx)
├── docker-compose.override.yml  # Overrides SOLO desarrollo local
├── config/                      # Settings modulares (base/dev/prod)
├── apps/
│   ├── core/                    # Multi-tenancy, AuditLog, validadores RUT, comandos
│   ├── accounts/                # User, MembresiaCondominio, login, selector comunidad
│   ├── units/                   # Torre, Unidad, Residente, portal residente
│   ├── visits/                  # Visita, PreAutorizacion, libro de visitas, API DRF
│   └── parking/                 # Estacionamiento (mantenedor), EstacionamientoVisita, Bloqueo, API DRF, capacidad
├── frontend/                    # React + Vite (consola tiempo real)
├── templates/                   # Django Templates + Tailwind CSS
├── static/                      # CSS/JS base + bundle compilado de Vite
├── docker/                      # Nginx default.conf + entrypoint.sh
└── tests/                       # Suite de tests unitarios e integración
```

---

## 5. Roles y Credenciales de Prueba

Todos los usuarios demo usan la contraseña **`Miumbral123!`**.

| Usuario | Rol | Comunidad | Landing |
| :--- | :--- | :--- | :--- |
| `admin` | ADMIN (multi-comunidad) | Parque Gambino + Mirador Santiago | `/admin-edificio/` |
| `conserje.parque` | CONSERJE | Parque Gambino | `/conserjeria/consola/` |
| `comite.parque` | COMITE (solo lectura) | Parque Gambino | `/admin-edificio/actividad/` |
| `residente.parque` | RESIDENTE | Parque Gambino | `/residente/` |
| `conserje.mirador` | CONSERJE | Mirador Santiago | `/conserjeria/consola/` |
| `comite.mirador` | COMITE | Mirador Santiago | `/admin-edificio/actividad/` |
| `residente.mirador` | RESIDENTE | Mirador Santiago | `/residente/` |

---

## 6. Instalación y Ejecución (desarrollo local)

### Requisitos
- Python 3.12+, Node 18+, Docker + Docker Compose.

### Pasos
```bash
# 1. Entorno virtual y dependencias
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Variables de entorno
cp .env.example .env
# Para desarrollo local fuera de Docker, fijar en .env:
#   POSTGRES_HOST=localhost
#   POSTGRES_PORT=5434

# 3. Base de datos PostgreSQL (Docker, solo el servicio db)
docker compose up -d db

# 4. Migraciones y datos de demostración
python manage.py migrate
python manage.py seed_demo_data

# 5. Compilar el frontend React (consola)
cd frontend && npm install && npm run build && cd ..

# 6. Servidor de desarrollo
python manage.py runserver
```

Abrir `http://127.0.0.1:8000/login/` y entrar con un usuario demo.

> Nota: en desarrollo se usa `runserver` (settings `dev`, `DEBUG=True`). El servicio `web` de Docker Compose usa settings de producción con `SECURE_SSL_REDIRECT=True`, por lo que **no** se usa `docker compose up` completo para probar en local por HTTP.

### Tests
```bash
python manage.py test
```
La suite cubre: validador RUT, aislamiento multi-comunidad (anti-IDOR), RBAC, flujo de visitas (registro, validación cruzada, consumo de pre-autorización, detección en vivo y autocompletado de visitantes frecuentes RUT/QR, rechazo de box bloqueado), API de parking (status/bloqueos/checkout), **mantenedor de estacionamientos (CRUD ADMIN, motivo obligatorio, impacto en capacidad y anti-IDOR)**, gestión de usuarios/roles (búsqueda, filtros y vinculación Residente↔Usuario) y purga Ley 21.442.

---

## 7. API REST (`/api/v1/`)

Todos los endpoints requieren sesión autenticada + `condominio_activo` válido.

| Método | Endpoint | Roles |
| :--- | :--- | :--- |
| `GET` | `/api/v1/parking/status/` | ADMIN, CONSERJE, COMITE |
| `GET` | `/api/v1/parking/blocks/` | ADMIN, CONSERJE, COMITE |
| `POST` | `/api/v1/parking/blocks/` | ADMIN, CONSERJE |
| `PATCH` | `/api/v1/parking/blocks/<id>/` | ADMIN, CONSERJE |
| `GET` | `/api/v1/visits/active/` | ADMIN, CONSERJE, COMITE |
| `POST` | `/api/v1/visits/<id>/checkout/` | ADMIN, CONSERJE |

### Endpoints de apoyo en conserjería (JSON)

| Método | Endpoint | Roles | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/conserjeria/api/unidad/<id>/residentes/` | ADMIN, CONSERJE | Residentes + teléfonos y pre-autorizaciones de hoy (validación telefónica). |
| `GET` | `/conserjeria/api/unidad/<id>/preautorizacion/?rut=` | ADMIN, CONSERJE | Pre-autorización vigente en vivo (unidad + RUT + hoy). |
| `GET` | `/conserjeria/api/visitante/?rut=` | ADMIN, CONSERJE | Visitante frecuente dentro de la ventana de retención (RUT/QR). |

### Exportación y trazabilidad

La vista **Actividad** (`/admin-edificio/actividad/`, ADMIN y COMITE) muestra el historial de visitas y la bitácora de eventos. El botón **Exportar CSV** (`/admin-edificio/actividad/exportar-csv/`) descarga las visitas filtradas con BOM UTF-8 (compatible con Excel en español), sanitización anti-CSV-Injection y registro en `AuditLog`.

### Mantenedor de plataforma (solo superusuario)

`/plataforma/condominios/` gestiona los condominios de toda la plataforma (solo `is_superuser`; un ADMIN de edificio recibe 403). Permite crear (con membresía `ADMIN` automática), editar y dar de baja/reactivar condominios de forma **lógica** (`activo=False`, nunca DELETE, Ley 21.442).

### Mantenedor de estacionamientos (solo ADMIN)

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/admin-edificio/estacionamientos/` | Listado de espacios del condominio activo. |
| `GET/POST` | `/admin-edificio/estacionamientos/nuevo/` | Alta de espacio (`numero` único por condominio, `ubicacion`, `bloqueado`, `motivo`). |
| `GET/POST` | `/admin-edificio/estacionamientos/<id>/editar/` | Edición; `motivo` obligatorio si `bloqueado=True`, se limpia si se desbloquea. |
| `GET/POST` | `/admin-edificio/estacionamientos/<id>/eliminar/` | Baja; todas las acciones registran `AuditLog`. |

---

## 8. Flujo Local → GitHub → Despliegue en VPS Hostinger

URL pública en producción: **`https://umbral.soldevai.com`**

```mermaid
flowchart LR
    LOCAL["Entorno Local (Ubuntu)\nDjango + Vite + Tests (123 OK)"] -->|git push origin master| GH["GitHub\njavieresquivelt-ux/miumbral"]
    GH -->|git pull en /opt/miumbral| BUILD["Docker Multi-Stage Build\n(Node 20 Vite + Python 3.12)"]
    BUILD -->|172.18.0.1:8020| TRAEFIK["Traefik (VPS Hostinger)\nSSL Let's Encrypt (443)"]
    TRAEFIK -->|HTTPS| WEB["https://umbral.soldevai.com"]
```

### 1. Flujo de Trabajo y Despliegue Continuo
1. **Desarrollo y Verificación Local:**
   - Implementar cambios siguiendo HARNESS (`spec.md` / `task.md`).
   - Validar antes de subir:
     ```bash
     cd frontend && npm run build && cd ..
     .venv/bin/python manage.py check
     .venv/bin/python manage.py makemigrations --check --dry-run
     .venv/bin/python manage.py test
     ```
2. **Publicación en GitHub:**
   - Commits atómicos progresivos (sin `.env` ni secretos) y `git push origin master`.
3. **Despliegue / Actualización en VPS Hostinger (`/opt/miumbral`):**
   - El contenedor `nginx` interno escucha en `172.18.0.1:8020` (parametrizado con `MIUMBRAL_BIND` y `MIUMBRAL_PORT`) para coexistir sin interferir con otros servicios ni puertos `80`/`443` del VPS.
   - El `Dockerfile` multi-stage compila React/Vite con Node 20 dentro de la imagen y `docker/entrypoint.sh` ejecuta `migrate` + `collectstatic` automáticamente al iniciar.

```bash
# En el VPS (actualización continua tras push a GitHub)
cd /opt/miumbral
git pull origin master
docker compose -f docker-compose.yml up -d --build
```

### 2. Instalación Inicial y SSL en el VPS (referencia)

```bash
# 1. Clonar y crear .env de producción (nunca versionar)
git clone https://github.com/javieresquivelt-ux/miumbral.git /opt/miumbral
cd /opt/miumbral
# .env:
#   DJANGO_SETTINGS_MODULE=config.settings.prod
#   MIUMBRAL_BIND=172.18.0.1
#   MIUMBRAL_PORT=8020
#   DEBUG=False
#   SECRET_KEY=<secreto aleatorio largo>
#   ALLOWED_HOSTS=umbral.soldevai.com
#   CSRF_TRUSTED_ORIGINS=https://umbral.soldevai.com
#   POSTGRES_DB / POSTGRES_USER / POSTGRES_PASSWORD

# 2. Construir e iniciar stack + poblar datos demo
docker compose -f docker-compose.yml up -d --build
docker compose -f docker-compose.yml exec web python manage.py seed_demo_data

# 3. Enrutar HTTPS en Traefik (/etc/easypanel/traefik/config/miumbral.yaml)
#    apuntando umbral.soldevai.com -> http://172.18.0.1:8020 con certResolver: letsencrypt

# 4. Verificación final
curl -I https://umbral.soldevai.com/login/
```

### Seguridad en producción
- `DEBUG=False`, `SECRET_KEY` desde `.env` (prod.py exige su presencia).
- `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_*`.
- `CSRF_COOKIE_HTTPONLY=False` (solo para que React lea `csrftoken`); protección CSRF activa en todo `POST/PATCH/DELETE`.
- `.env`, `.sqlite3`, `node_modules/` y `static/frontend/` fuera de Git.
- No se requiere CORS: el frontend se sirve desde el mismo dominio (same-origin).

### Cumplimiento Ley N° 21.442
```bash
# Programar en crontab (ej. diario a las 03:00)
0 3 * * * cd /ruta/miumbral && docker compose -f docker-compose.yml exec -T web python manage.py purge_expired_visits >> /var/log/miumbral-purge.log 2>&1
```

---

## 9. Guía de Demo Reproducible (guion de 5 minutos)

> Requisito previo: `docker compose up -d db`, `migrate`, `seed_demo_data`, `npm run build`, `runserver`.

| Tiempo | Acción | Qué mostrar |
| :--- | :--- | :--- |
| 0:00–0:30 | Contexto | Problema del cuaderno físico; propuesta MiUmbral + Ley 21.442. |
| 0:30–1:00 | Login `admin` | Autenticación única y **selector de comunidad** (multi-comunidad). |
| 1:00–1:30 | Admin | Configura `meses_retencion_datos`; mantenedores de torres/unidades/residentes y de **estacionamientos** (la cantidad de espacios define la capacidad total; bloqueo estructural por espacio). |
| 1:30–2:00 | Login `residente.parque` | Crea una **pre-autorización** para su visita. |
| 2:00–3:00 | Login `conserje.parque` | Consola React: estacionamientos en tiempo real, temporizador 4h (verde/amarillo/rojo) y bloqueo por mantención. |
| 3:00–3:45 | Conserje → nueva visita | Registro *keyboard-first* (F2/F3), validación RUT Módulo 11, validación telefónica cruzada, **detección en vivo de pre-autorización** (banner verde) y **autocompletado de visitante frecuente** (RUT/QR). |
| 3:45–4:15 | Checkout | Salida de un vehículo excedido → `tiempo_excedido` marcado; cupo liberado. |
| 4:15–4:45 | Login `comite.parque` | Módulo **Actividad** (solo lectura): métricas, historial de visitas, excesos y bitácora `AuditLog`. |
| 4:45–5:00 | Cierre | `purge_expired_visits` (anonimización Ley 21.442) + suite de tests (`python manage.py test`). |

---

## 10. Autor

- **Autor:** Javier Esquivel — Máster en Desarrollo Full Stack, Conquer Blocks.
- **Repositorio:** [github.com/javieresquivelt-ux/miumbral](https://github.com/javieresquivelt-ux/miumbral)
