(() => {
  const preference = matchMedia('(prefers-color-scheme: dark)');
  function sync() {
    let saved;
    try { saved = localStorage.getItem('ar-portfolio-theme'); } catch {}
    document.documentElement.dataset.theme = ['light','dark'].includes(saved)
      ? saved : preference.matches ? 'dark' : 'light';
  }
  sync();
  preference.addEventListener?.('change', sync);
  addEventListener('pageshow', sync);
  addEventListener('storage', event => { if (!event.key || event.key === 'ar-portfolio-theme') sync(); });
})();
