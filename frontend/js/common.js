/* Shared client-side utilities: API calls, accessible validation, and session history */
(() => {
  const HISTORY_KEY = 'digitora_session_reports_v1';

  // Polite live region for screen-reader announcements
  const announcer = document.createElement('div');
  announcer.setAttribute('aria-live', 'polite');
  announcer.className = 'visually-hidden';
  document.addEventListener('DOMContentLoaded', () => {
    document.body.append(announcer);
  });

  function announce(message) {
    announcer.textContent = '';
    setTimeout(() => {
      announcer.textContent = message;
    }, 60);
  }

  function escapeHtml(value) {
    const div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML;
  }

  function getSessionHistory() {
    try {
      const raw = sessionStorage.getItem(HISTORY_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveReportToHistory(report) {
    if (!report || typeof report !== 'object') return;
    const history = getSessionHistory();
    history.unshift(report);
    // Keep session storage bounded
    if (history.length > 100) {
      history.length = 100;
    }
    try {
      sessionStorage.setItem(HISTORY_KEY, JSON.stringify(history));
    } catch {
      // Ignore storage quota issues in restricted browsing contexts
    }
  }

  function clearSessionHistory() {
    try {
      sessionStorage.removeItem(HISTORY_KEY);
    } catch {
      // Ignore storage errors
    }
  }

  function setFieldError(inputEl, message) {
    if (!inputEl) return;
    const errorId = inputEl.dataset.error;
    const errorEl = errorId ? document.getElementById(errorId) : null;
    if (message) {
      inputEl.setAttribute('aria-invalid', 'true');
      inputEl.classList.add('user-invalid-fallback');
      if (errorEl) {
        errorEl.textContent = message;
        errorEl.classList.add('visible');
        const ids = (inputEl.getAttribute('aria-describedby') || '')
          .split(/\s+/)
          .filter((id) => id && id !== errorId);
        ids.push(errorId);
        inputEl.setAttribute('aria-describedby', ids.join(' '));
      }
    } else {
      inputEl.setAttribute('aria-invalid', 'false');
      inputEl.classList.remove('user-invalid-fallback');
      if (errorEl) {
        errorEl.textContent = '';
        errorEl.classList.remove('visible');
        const ids = (inputEl.getAttribute('aria-describedby') || '')
          .split(/\s+/)
          .filter((id) => id && id !== errorId);
        if (ids.length) {
          inputEl.setAttribute('aria-describedby', ids.join(' '));
        } else {
          inputEl.removeAttribute('aria-describedby');
        }
      }
    }
  }

  function checkDigitsInput(rawValue, options = {}) {
    const trimmed = String(rawValue || '').trim();
    if (!trimmed) {
      return {
        ok: false,
        value: trimmed,
        message: options.emptyMessage || 'This field is required. Please enter a sample number.',
      };
    }
    if (!/^\d+$/.test(trimmed)) {
      return {
        ok: false,
        value: trimmed,
        message: 'Digits only: please enter digits 0–9 without letters, spaces, or symbols.',
      };
    }
    if (options.exactLength && trimmed.length !== options.exactLength) {
      return {
        ok: false,
        value: trimmed,
        message: `Wrong length: expected ${options.exactLength} digits, but you entered ${trimmed.length}.`,
      };
    }
    if (options.minLength && trimmed.length < options.minLength) {
      return {
        ok: false,
        value: trimmed,
        message: `Too short: please enter at least ${options.minLength} digits (you entered ${trimmed.length}).`,
      };
    }
    if (options.maxLength && trimmed.length > options.maxLength) {
      return {
        ok: false,
        value: trimmed,
        message: `Too long: please enter at most ${options.maxLength} digits (you entered ${trimmed.length}).`,
      };
    }
    return { ok: true, value: trimmed, message: '' };
  }

  async function postJson(endpoint, payload, { loadingEl, submitBtn } = {}) {
    if (loadingEl) loadingEl.classList.add('active');
    if (submitBtn) submitBtn.disabled = true;

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (data.report) {
        saveReportToHistory(data.report);
      }
      return data;
    } catch {
      return {
        valid: false,
        success: false,
        status: 'network_error',
        message: 'Could not reach the Digitora Flask backend. Make sure the server is running and try again.',
      };
    } finally {
      if (loadingEl) loadingEl.classList.remove('active');
      if (submitBtn) submitBtn.disabled = false;
    }
  }

  function renderBreakdownTable(breakdown) {
    if (!breakdown || !Array.isArray(breakdown.steps) || !breakdown.steps.length) {
      return '';
    }
    const isLuhn = breakdown.steps[0].doubled !== undefined;
    const rows = breakdown.steps
      .map((step) => {
        if (isLuhn) {
          return `<tr>
            <td>#${escapeHtml(step.position)}</td>
            <td><code>${escapeHtml(step.digit)}</code></td>
            <td>${step.doubled ? '× 2 (doubled)' : '× 1 (kept)'}</td>
            <td>${escapeHtml(step.contribution)}</td>
          </tr>`;
        }
        return `<tr>
          <td>#${escapeHtml(step.position)}</td>
          <td><code>${escapeHtml(step.digit)}</code></td>
          <td>× ${escapeHtml(step.weight)}</td>
          <td>${escapeHtml(step.contribution)}</td>
        </tr>`;
      })
      .join('');

    return `
      <details class="breakdown-details" style="margin-block-start: 1rem;">
        <summary style="cursor: pointer; font-weight: 600;">View step-by-step calculation (${escapeHtml(breakdown.algorithm)})</summary>
        <p class="hint" style="margin-block: 0.5rem;">
          Weighted sum = <strong>${escapeHtml(breakdown.weighted_sum)}</strong>,
          Remainder mod 10 = <strong>${escapeHtml(breakdown.mod_10)}</strong>,
          Expected check digit = (10 − ${escapeHtml(breakdown.mod_10)}) mod 10 = <strong>${escapeHtml(breakdown.check_digit)}</strong>.
        </p>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Step-by-step check digit calculation">
          <table>
            <thead>
              <tr>
                <th>Position</th>
                <th>Digit</th>
                <th>Rule / Weight</th>
                <th>Contribution</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </details>
    `;
  }

  // Initialize aria-invalid="false" on inputs and clear field errors as user types
  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('input, select').forEach((el) => {
      if (!el.hasAttribute('aria-invalid')) {
        el.setAttribute('aria-invalid', 'false');
      }
    });
    document.addEventListener('input', (e) => {
      if (e.target.matches('input[data-error]')) {
        setFieldError(e.target, '');
      }
    });
  });

  window.Digitora = {
    announce,
    escapeHtml,
    getSessionHistory,
    saveReportToHistory,
    clearSessionHistory,
    setFieldError,
    checkDigitsInput,
    postJson,
    renderBreakdownTable,
  };
})();
