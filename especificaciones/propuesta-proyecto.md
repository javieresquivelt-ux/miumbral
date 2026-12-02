# PROPUESTA DE PROYECTO FINAL DE MÁSTER (PFM)
**Título del Proyecto:** MiUmbral — Plataforma Web Multi-Comunidad para Control de Acceso y Estacionamientos de Visita  
**Alumno:** Javier Esquivel  
**Programa:** Máster en Desarrollo Full Stack — Conquer Blocks  
**Repositorio:** https://github.com/javieresquivelt-ux/miumbral  

---

## 1. Definición del Problema y Solución Propuesta
En comunidades residenciales y condominios organizados en Chile (regidos por la Ley N° 21.442 de Copropiedad Inmobiliaria), el control de acceso en conserjería suele llevarse mediante cuadernos físicos escritos a mano. Esto ocasiona lentitud en horarios punta, escritura ilegible, pérdida de trazabilidad, falta de validación cruzada con residentes y descontrol en el límite de 4 horas de los estacionamientos de visita.

**MiUmbral** resuelve esta problemática mediante una plataforma web SaaS multi-comunidad accesible desde una URL única (`miumbral.cl`), con aislamiento lógico de datos por condominio (`condominio_id`). Digitaliza el libro de visitas, valida ingresos por llamada telefónica o pre-autorización, monitorea en tiempo real el tiempo de permanencia de los vehículos de visita y automatiza la retención/anonimización de datos personales conforme a la normativa chilena.

## 2. Tipos de Usuarios (Roles)
1. **Administrador del Edificio:** Configura parámetros de su condominio (capacidad total de estacionamientos, meses de retención de datos), gestiona usuarios, unidades y residentes, y consulta reportes. Si gestiona más de un edificio, puede cambiar de comunidad desde la misma sesión.
2. **Conserje:** Opera la consola diaria de recepción; registra ingresos y salidas de visitas (peatonales, técnicas y vehiculares), valida autorizaciones telefónicas con residentes y gestiona bloqueos puntuales de estacionamientos por mantención.
3. **Comité de Administración:** Perfil de solo lectura y auditoría para supervisar métricas de flujo, bitácora de eventos e infracciones por exceso de tiempo en estacionamientos.
4. **Residente / Copropietario:** Consulta el historial de visitas a su departamento, actualiza sus teléfonos de contacto y crea pre-autorizaciones para agilizar el ingreso de sus invitados.

## 3. Alcance Funcional Mínimo (6 Funcionalidades Core)
1. **Autenticación Única y Control de Acceso Multi-Comunidad (RBAC):** Inicio de sesión centralizado con membresías por condominio y permisos diferenciados para los 4 roles.
2. **Mantenedor de Unidades y Directorio de Residentes:** Gestión de torres, departamentos, sala de eventos y teléfonos de contacto para validación cruzada en conserjería.
3. **Libro de Visitas Digital (Peatonal, Técnica y Sala de Eventos):** Registro con validación matemática de RUT chileno (Módulo 11), estado de autorización telefónica y registro rápido de salida (check-out).
4. **Control de Estacionamientos de Visita en Tiempo Real (React + DRF):** Gestión de capacidad total vs. operativa (descontando cupos en mantención), temporizador regresivo de 4 horas con alertas visuales y bloqueo automático sin cupos libres.
5. **Pre-autorización de Visitas por Residentes:** Portal donde el residente registra visitas esperadas para acelerar su validación en portería.
6. **Auditoría y Cumplimiento Normativo (Ley 21.442):** Bitácora de acciones y comando programado de anonimización/purga de datos personales antiguos según los meses parametrizados por el administrador (12 meses por defecto).

## 4. Arquitectura de la Solución
La aplicación implementa una arquitectura monolítica híbrida sobre Docker con aislamiento lógico multi-comunidad (`condominio_id`): **Django 5 + Django Templates + Tailwind CSS** gestionan la seguridad, el enrutamiento y los mantenedores, mientras que **Django REST Framework (DRF)** expone una API JSON consumida por **React** para la consola operativa en tiempo real.

```mermaid
flowchart LR
    subgraph Cliente["Navegador Web (URL Única: miumbral.cl)"]
        HTML["Vistas Django Templates\n(Tailwind CSS + Modo Claro/Oscuro)"]
        REACT["Módulo Interactivo React (Vite)\n(Consola Visitas Activas y Parking 4h)"]
    end

    subgraph Servidor["VPS Hostinger (Docker Compose + HTTPS Nginx)"]
        DJANGO["Backend Django 5\n(Auth RBAC, Contexto Condominio, Validación RUT)"]
        DRF["API REST (Django REST Framework)\n(/api/v1/parking/ & /api/v1/visits/)"]
        CRON["Comando Programado\n(Purga / Anonimización Ley 21.442)"]
    end

    DB[("PostgreSQL 16\nAislamiento Lógico por condominio_id")]

    HTML <-->|HTTP / Formularios CSRF| DJANGO
    REACT <-->|JSON / Fetch API| DRF
    DJANGO <--> ORM[(Django ORM + TenantMixin)] <--> DB
    DRF <--> ORM
    CRON --> ORM