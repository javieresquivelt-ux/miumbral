(function () {
  'use strict';

  var KEY = 'mi-umbral-theme';
  var html = document.documentElement;
  var button = document.getElementById('theme-toggle');
  var icon = document.getElementById('theme-toggle-icon');

  if (!button || !icon) {
    return;
  }

  function updateIcon(theme) {
    icon.textContent = theme === 'dark' ? '☀️' : '🌙';
  }

  function setTheme(theme) {
    html.classList.toggle('dark', theme === 'dark');
    try {
      localStorage.setItem(KEY, theme);
    } catch (e) {
      // localStorage puede no estar disponible (modo incógnito); se ignora.
    }
    updateIcon(theme);
  }

  button.addEventListener('click', function () {
    setTheme(html.classList.contains('dark') ? 'light' : 'dark');
  });

  updateIcon(html.classList.contains('dark') ? 'dark' : 'light');
})();
