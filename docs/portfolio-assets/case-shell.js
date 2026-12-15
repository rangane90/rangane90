(() => {
  'use strict';
  const root = document.documentElement;
  const key = 'ar-portfolio-theme';
  const media = matchMedia('(prefers-color-scheme: dark)');
  const sun = 'M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z';
  const moon = 'M20.4 15.3A8.8 8.8 0 0 1 8.8 3.6a8.8 8.8 0 1 0 11.6 11.7Z';
  let temporary;
  let button;
  function sync() {
    let saved;
    try { saved = localStorage.getItem(key); } catch {}
    const mode = temporary || (saved === 'dark' || saved === 'light' ? saved : media.matches ? 'dark' : 'light');
    root.dataset.theme = mode;
    if (button) {
      button.setAttribute('aria-pressed', String(mode === 'dark'));
      button.querySelector('path').setAttribute('d', mode === 'dark' ? sun : moon);
    }
  }
  sync();
  function connect() {
    button = document.querySelector('.pf-case-theme, #theme');
    if (!button) return;
    button.addEventListener('click', () => {
      const mode = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(key, mode); temporary = undefined; }
      catch { temporary = mode; }
      sync();
    });
    sync();
    button.hidden = false;
  }
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', connect, {once:true});
  else connect();
  media.addEventListener?.('change', sync);
  addEventListener('pageshow', sync);
  addEventListener('storage', event => { if (!event.key || event.key === key) { temporary = undefined; sync(); } });
})();
