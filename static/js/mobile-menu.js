(function () {
  'use strict';

  var button = document.getElementById('mobile-menu-toggle');
  var menu = document.getElementById('mobile-menu');
  if (!button || !menu) return;

  function isOpen() {
    return !menu.classList.contains('hidden');
  }

  function open() {
    menu.classList.remove('hidden');
    button.setAttribute('aria-expanded', 'true');
  }

  function close() {
    menu.classList.add('hidden');
    button.setAttribute('aria-expanded', 'false');
  }

  button.addEventListener('click', function (e) {
    e.stopPropagation();
    if (isOpen()) close();
    else open();
  });

  // Cierra el menú al activar un enlace o el botón de salida.
  menu.addEventListener('click', function (e) {
    if (e.target.closest('a, button[type="submit"]')) close();
  });

  // Cierra al hacer click fuera del menú.
  document.addEventListener('click', function (e) {
    if (isOpen() && !menu.contains(e.target) && !button.contains(e.target)) close();
  });

  // Esc cierra el menú; stopImmediatePropagation evita que keyboard-shortcuts.js
  // dispare además el back-nav (se carga después de este script).
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && isOpen()) {
      e.stopImmediatePropagation();
      close();
    }
  });
})();
