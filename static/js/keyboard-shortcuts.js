(function () {
  'use strict';

  // Atajos keyboard-first de conserjería. Solo activos en vistas marcadas con
  // `data-shortcuts="conserjeria"` en <body>.
  function activo() {
    return document.body.getAttribute('data-shortcuts') === 'conserjeria';
  }

  document.addEventListener('keydown', function (e) {
    if (!activo()) return;

    var key = e.key;

    // Esc cierra modales (notifica a la app React mediante evento propio).
    if (key === 'Escape') {
      window.dispatchEvent(new CustomEvent('miumbral:esc'));
      return;
    }

    // F2 / Alt+N -> Nueva visita
    if (key === 'F2' || (e.altKey && (key === 'n' || key === 'N'))) {
      e.preventDefault();
      window.location.href = '/conserjeria/visita/';
      return;
    }

    // F3 / Alt+T -> Visita técnica
    if (key === 'F3' || (e.altKey && (key === 't' || key === 'T'))) {
      e.preventDefault();
      window.location.href = '/conserjeria/visita/?tipo=TECNICA';
      return;
    }

    // F4 / Alt+S -> Buscar salida (consola)
    if (key === 'F4' || (e.altKey && (key === 's' || key === 'S'))) {
      e.preventDefault();
      window.location.href = '/conserjeria/consola/';
      return;
    }

    // Alt+P -> Ajustar estacionamientos
    if (e.altKey && (key === 'p' || key === 'P')) {
      e.preventDefault();
      window.location.href = '/conserjeria/consola/';
      return;
    }
  });
})();
