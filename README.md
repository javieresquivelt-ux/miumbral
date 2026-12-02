# MiUmbral (`miumbral.cl`)

Plataforma web multi-comunidad para control de acceso peatonal, técnico y de estacionamientos de visita en condominios organizados en Chile (caso piloto: **Condominio Parque Gambino, Santiago de Chile**), diseñada bajo cumplimiento de la **Ley N° 21.442 de Copropiedad Inmobiliaria** y desarrollada como **Proyecto Final de Máster (PFM) — Full Stack (Conquer Blocks)**.

---

## 1. Objetivos del Proyecto

- **Objetivo Real:** Reemplazar el cuaderno físico de conserjería por una herramienta rápida (*keyboard-first*) con validación matemática de RUT chileno (Módulo 11), validación telefónica cruzada con residentes y control en tiempo real del límite de **4 horas** en estacionamientos de visita.
- **Arquitectura Multi-Comunidad:** Acceso desde URL única (`/login/`) con aislamiento lógico por `condominio_id` (`CondominioContextMiddleware` + `TenantQuerySetMixin`) y 4 roles (`ADMIN`, `CONSERJE`, `COMITE`, `RESIDENTE`).
- **Objetivo Académico (PFM):** Integrar backend sólido en Django 5 + API REST en DRF + consola interactiva en React (Vite) consumiendo datos reales en producción HTTPS, con tests automatizados y trazabilidad completa.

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

---

## 3. Modelo Entidad-Relación (ERD)

```mermaid
erDiagram
    CONDOMINIO ||--|{ MEMBRESIA_CONDOMINIO : agrupa
    USER ||--|{ MEMBRESIA_CONDOMINIO : pertenece
    CONDOMINIO ||--|{ TORRE : contiene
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

*(Se actualizará conforme avancen los hitos de `task.md`)*

- `config/`: Configuración Django modular (`base.py`, `dev.py`, `prod.py`).
- `apps/core/`: Multi-tenancy (`CondominioContextMiddleware`, `TenantQuerySetMixin`), `Condominio`, `AuditLog`, validador RUT Módulo 11, comandos `seed_demo_data` y `purge_expired_visits`.
- `apps/accounts/`: Usuario, `MembresiaCondominio`, login único y selector de comunidad.
- `apps/units/`: `Torre`, `Unidad`, `Residente` y portal de residente.
- `apps/visits/`: `Visita`, `PreAutorizacion` y libro de visitas digital.
- `apps/parking/`: `EstacionamientoVisita`, `BloqueoEstacionamiento` y endpoints DRF `/api/v1/`.
- `frontend/`: Aplicación React + Vite compilada en `static/frontend/`.
- `templates/`: Plantillas Django + Tailwind CSS (Claro/Oscuro).
- `docker/`: Configuración Nginx y despliegue.
- `tests/`: Pruebas unitarias y de integración (incluyendo aislamiento multi-comunidad).

---

## 5. Instalación y Ejecución

*(Las instrucciones detalladas de `.env`, Docker Compose, migraciones, `seed_demo_data`, `npm run build` y `python manage.py test` se completarán durante la fase de ejecución.)*

### Variables de Entorno
Copiar `.env.example` a `.env` y configurar las credenciales locales o de producción (nunca subir `.env` al repositorio).

### Credenciales de Prueba (Demo)
*(Se documentarán tras implementar `seed_demo_data` —base en el Hito 2, completo en el Hito 5— para los 4 roles y las 2 comunidades de ejemplo.)*

### URL Pública
- Producción: `https://miumbral.cl` *(temporal: `https://cystec.cloud`)*

---

## 6. Autor y Agradecimientos

- **Autor:** Javier Esquivel — Máster en Desarrollo Full Stack, Conquer Blocks.
- **Repositorio:** [github.com/javieresquivelt-ux/miumbral](https://github.com/javieresquivelt-ux/miumbral)
