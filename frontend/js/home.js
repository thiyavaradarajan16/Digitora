(() => {
  document.addEventListener('DOMContentLoaded', async () => {
    const healthEl = document.getElementById('backend-health');
    const countEl = document.getElementById('session-count');

    const history = window.Digitora.getSessionHistory();
    if (countEl) {
      countEl.textContent = `Session tests: ${history.length}`;
    }

    if (healthEl) {
      try {
        const res = await fetch('/api/health');
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          healthEl.classList.add('ok');
          healthEl.textContent = `Backend Online (${data.service} v${data.version})`;
        } else {
          healthEl.classList.add('err');
          healthEl.textContent = 'Backend Warning: unexpected status';
        }
      } catch {
        healthEl.classList.add('err');
        healthEl.textContent = 'Backend Offline: unable to reach Flask API';
      }
    }
  });
})();
