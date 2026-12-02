(function () {
  'use strict';

  // Atajos keyboard-first de MiUmbral.
  // - Conserjería (F2/F3/F4/Alt+P): solo en vistas con `data-shortcuts="conserjeria"`.
  // - Navegación "volver" (Alt+ArrowLeft) y Esc: en cualquier vista autenticada
  //   que tenga un elemento con `data-back-url`.

  function isConserjeria() {
    return document.body.getAttribute('data-shortcuts') === 'conserjeria';
  }

  function backElement() {
    return document.querySelector('[data-back-url]');
  }

  function focusEditable() {
    var el = document.activeElement;
    if (!el || !el.tagName) return false;
    var tag = el.tagName.toLowerCase();
    return tag === 'input' || tag === 'select' || tag === 'textarea';
  }

  document.addEventListener('keydown', function (e) {
    var key = e.key;

    // Alt+ArrowLeft -> volver a la URL padre (data-back-url).
    if (e.altKey && key === 'ArrowLeft') {
      var back = backElement();
      if (back && back.getAttribute('data-back-url')) {
        e.preventDefault();
        window.location.href = back.getAttribute('data-back-url');
      }
      return;
    }

    // Esc -> cerrar modal (si hay uno) o volver en sub-vistas con data-back-url.
    if (key === 'Escape') {
      if (document.querySelector('.modal-backdrop')) {
        window.dispatchEvent(new CustomEvent('miumbral:esc'));
        return;
      }
      var back2 = backElement();
      if (back2 && back2.getAttribute('data-back-url') && !focusEditable()) {
        e.preventDefault();
        window.location.href = back2.getAttribute('data-back-url');
      }
      return;
    }

    // A partir de aquí solo aplican los atajos de conserjería.
    if (!isConserjeria()) return;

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
