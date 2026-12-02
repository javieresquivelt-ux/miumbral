# Protocolo de Agentes IA (HARNESS) — MiUmbral

Este documento define las reglas obligatorias de operación para los modelos y agentes IA que trabajen en el repositorio **MiUmbral**.

---

## 0. Roles de Modelos IA y Doble Propósito del Proyecto

### Flujo de Trabajo Multi-Modelo
El desarrollo opera bajo una separación explícita de responsabilidades entre dos modelos:
1. **Modelo Planificador / Arquitecto — Antigravity (Gemini 4):**
   - Responsable de las fases **ANALIZAR**, **PLANIFICAR**, diseño de arquitectura, definición de contratos (`spec.md`, `task.md`), revisión de seguridad/aislamiento multi-comunidad y validación final de hitos.
   - No escribe código de aplicación sin aprobación previa del usuario en la fase **APROBAR**.
2. **Modelo Ejecutor / Coder — OpenCode (DeepSeek):**
   - Responsable de la fase **EJECUTAR**, implementando cada tarea atómica de `task.md` estrictamente conforme a `spec.md` y a las convenciones de este documento.
   - Debe respetar el stack definido, ejecutar las pruebas de cada hito, generar commits pequeños y progresivos, y registrar decisiones/errores en `memory.md` (fases **REGISTRAR** y **APRENDER**).

### Doble Propósito Esencial (Innegociable)
Toda decisión técnica y de producto debe satisfacer simultáneamente ambos pilares:
1. **Producto Real Comercializable (`miumbral.cl`):** Resuelve una necesidad real de control de acceso y estacionamientos de visita en comunidades residenciales en Chile (piloto: Condominio Parque Gambino), con arquitectura SaaS multi-comunidad (`condominio_id`), seguridad anti-IDOR, UX *keyboard-first* y cumplimiento de la Ley N° 21.442, preparada para escalar y comercializarse.
2. **Proyecto Final de Máster (PFM — Conquer Blocks):** Cumple al 100% la rúbrica académica (Django 5 + API DRF propia + consola React consumiendo datos reales en producción HTTPS, tests automatizados, historial limpio de commits y trazabilidad completa en `memory.md` para la Memoria PDF y defensa oral).

---

## 1. Ciclo HARNESS Obligatorio

Todo cambio o hito del proyecto debe seguir estrictamente el flujo:
`ANALIZAR → PLANIFICAR → APROBAR → EJECUTAR → REGISTRAR → APRENDER`

1. **ANALIZAR:** Leer `spec.md`, `task.md` y `memory.md` antes de proponer o tocar código.
2. **PLANIFICAR:** Desglosar el trabajo en tareas atómicas verificables en `task.md`.
3. **APROBAR:** Detenerse y solicitar confirmación explícita del usuario antes de iniciar la ejecución de un plan o cambio arquitectónico mayor.
4. **EJECUTAR:** Implementar tarea por tarea en orden, respetando el stack definido (sin librerías prohibidas) y ejecutando tests tras cada hito.
5. **REGISTRAR:** Actualizar `memory.md` con decisiones técnicas, medidas de seguridad aplicadas, errores resueltos y uso de IA (insumo directo para la Memoria PDF del PFM).
6. **APRENDER:** Documentar patrones reutilizables y restricciones descubiertas para evitar regresiones futuras.

---

## 2. Convenciones de Código

### Python / Django / DRF
- Seguir PEP 8, nombres descriptivos en español para el dominio (`Condominio`, `Visita`, `EstacionamientoVisita`) y en inglés para infraestructura (`TenantQuerySetMixin`, `CondominioContextMiddleware`, `AuditLog`).
- **Aislamiento Multi-Comunidad Obligatorio:** Ninguna vista, serializer o queryset de datos de condominio puede omitir el filtro por `condominio_activo`. Siempre usar `TenantQuerySetMixin` o validación explícita contra `request.condominio_activo`.
- **Lógica de Negocio:** Mantener las vistas delgadas; extraer cálculos complejos (ej. cupos operativos de estacionamiento, validación RUT Módulo 11, anonimización) a `services.py` o `validators.py`.
- **Seguridad:** Prohibido usar `mark_safe` con input de usuario, prohibido `@csrf_exempt` en APIs consumidas por React, prohibido hardcodear `SECRET_KEY`, contraseñas o tokens.

### React / Vite / JavaScript
- Componentes funcionales pequeños, con hooks limpios (`useState`, `useEffect`, `useCallback`).
- Todas las llamadas `fetch()` mutantes (`POST`, `PATCH`, `DELETE`) deben incluir `credentials: 'same-origin'` y el header `X-CSRFToken` leído desde la cookie `csrftoken` o meta tag.
- Manejo explícito de estados `loading`, `error` y `empty`.

### UI Keyboard-First y Accesibilidad
- En formularios operativos de conserjería, usar `autofocus` en el primer campo clave.
- Mantener orden lógico de `tabindex` y soporte para `Enter` y `Esc`.
- Todo componente visual debe soportar modo Claro y modo Oscuro (`dark:` de Tailwind).

---

## 3. Política de Commits Progresivos (Requisito PFM)

La rúbrica del Máster evalúa un historial de commits limpio, pequeño y progresivo (no un único commit gigante al final):
- Hacer un commit atómico al completar cada tarea/sub-hito verificado.
- Formato recomendado (Conventional Commits en español o inglés claro):
  - `chore: ...` (configuración inicial, docker, `.env.example`)
  - `feat(core): ...` (modelos base, middleware multi-tenant, validador RUT)
  - `feat(visits): ...` (libro de visitas, pre-autorizaciones)
  - `feat(parking): ...` (API DRF de estacionamientos)
  - `feat(frontend): ...` (consola React + Vite)
  - `test: ...` (tests unitarios e integración)
  - `docs: ...` (README, memory, especificaciones)
- **Nunca** subir `.env`, bases de datos `.sqlite3`, `node_modules/` ni credenciales reales al repositorio.

---

## 4. Criterio de "Hecho" (Definition of Done)

Una tarea de `task.md` solo se marca como completada `[x]` cuando:
1. El código cumple con `spec.md`.
2. Se ejecutaron las pruebas relevantes (o verificación manual/script) sin errores.
3. Se registró cualquier decisión o hallazgo relevante en `memory.md`.
4. Los cambios están listos para un commit limpio y atómico.
