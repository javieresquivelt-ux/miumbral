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

---

## 2. Medidas de Seguridad Implementadas
*(Se registrarán conforme se implementen en los Hitoss 2–6)*

---

## 3. Errores Relevantes y Resoluciones

### [Hito 1 — 2026-12-02]
- **`python manage.py check` falla en 1.2 con `AUTH_USER_MODEL` (esperado):** Al configurar `AUTH_USER_MODEL = 'accounts.User'` antes de definir el modelo (Hito 2), `django.setup()` lanza `ImproperlyConfigured` durante el autodiscover de admin. Es el comportamiento previsto por el plan (criterio 1.2 difiere `check` al cierre de 2.2); se verificó que el scaffolding compila sin errores de sintaxis (`python -m compileall config apps` OK).
- **Tailwind en desarrollo vía CDN:** `base.html` usa el CDN de Tailwind con `darkMode: 'class'` como soporte temporal; se reemplazará por CSS compilado en `static/css/tailwind.css` en el Hito 5/producción (evita dependencia de red y mejora rendimiento).

---

## 4. Registro de Uso de Herramientas de IA (Obligatorio PFM)

---

## 4. Registro de Uso de Herramientas de IA (Obligatorio PFM)
- **Flujo Multi-Modelo Definido:**
  - **Modelo Planificador / Arquitecto:** Antigravity (Gemini 4) — análisis de requerimientos, diseño de arquitectura, contratos API, modelo de datos y plan maestro HARNESS (`spec.md`, `agent.md`, `task.md`).
  - **Modelo Ejecutor / Coder:** OpenCode (DeepSeek) — implementación tarea por tarea de `task.md`, pruebas y commits progresivos.
- **Fase Planificación:** Asistencia de Antigravity (Gemini 4) para estructurar `spec.md`, `agent.md`, `task.md` y validar alineación con el objetivo comercial (Condominio Parque Gambino / `miumbral.cl`) y la rúbrica de Conquer Blocks (`Guia_PFM_FullStack_v2.pdf`, `modelodatos.txt`).
- **Revisión Cruzada Planificador ↔ Ejecutor:** El modelo ejecutor (OpenCode / DeepSeek) auditó el plan inicial proponiendo 10 mejoras (dependencias explícitas 3.2→4.1, migraciones por tarea, `seed_demo_data` temprano, tests distribuidos por hito, checkout unificado peatonal/vehicular, consumo de `PreAutorizacion`, Tailwind/tema desde Hito 1, tarea explícita de deploy HTTPS, guía de demo reproducible). Todas fueron evaluadas y aceptadas por el Planificador en `spec.md` y `task.md` v2.
