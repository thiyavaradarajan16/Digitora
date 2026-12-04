(() => {
  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('card-form');
    const input = document.getElementById('card-input');
    const submitBtn = document.getElementById('card-submit');
    const clearBtn = document.getElementById('card-clear');
    const loadingEl = document.getElementById('card-loading');
    const resultEl = document.getElementById('card-result');

    function renderResult(data) {
      const { escapeHtml, renderBreakdownTable } = window.Digitora;
      const isValid = Boolean(data.valid);
      const cardClass = isValid ? 'is-success' : 'is-error';
      const badgeClass = isValid ? 'valid' : 'invalid';
      const badgeText = isValid ? '✓ Passes Luhn Check' : '✕ Fails Luhn Check';

      let comparisonHtml = '';
      if (data.entered_check_digit !== undefined && data.expected_check_digit !== undefined) {
        comparisonHtml = `
          <div class="compare-grid">
            <div class="compare-box">
              <span class="label">Safe Session Label</span>
              <span class="digits">${escapeHtml(data.masked_sample || data.input)}</span>
            </div>
            <div class="compare-box">
              <span class="label">Entered vs Expected Check Digit</span>
              <span class="digits">${escapeHtml(data.entered_check_digit)} vs ${escapeHtml(data.expected_check_digit)}</span>
            </div>
          </div>
        `;
      }

      const disclaimerHtml = data.disclaimer
        ? `<p style="margin: 0.75rem 0 0; font-size: 0.88rem;"><strong>Reminder:</strong> ${escapeHtml(data.disclaimer)}</p>`
        : '';

      resultEl.innerHTML = `
        <article class="result-card ${cardClass}">
          <div class="result-header">
            <span class="status-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
            <span class="code-chip">Luhn Mod-10</span>
          </div>
          <p style="margin: 0 0 0.5rem; font-weight: 600;">${escapeHtml(data.message)}</p>
          ${comparisonHtml}
          ${disclaimerHtml}
          ${renderBreakdownTable(data.breakdown)}
        </article>
      `;
      window.Digitora.announce(data.message);
    }

    let hasEdited = false;
    input.addEventListener('input', () => {
      hasEdited = true;
    });
    input.addEventListener('blur', () => {
      if (!hasEdited) return;
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter a sample test number.',
        minLength: 2,
        maxLength: 19,
      });
      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
      }
    });

    document.querySelectorAll('[data-card-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        input.value = btn.dataset.cardPreset;
        hasEdited = true;
        window.Digitora.setFieldError(input, '');
        form.requestSubmit();
      });
    });

    clearBtn.addEventListener('click', () => {
      input.value = '';
      hasEdited = false;
      window.Digitora.setFieldError(input, '');
      resultEl.innerHTML = '';
      input.focus();
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter a sample test number.',
        minLength: 2,
        maxLength: 19,
      });

      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
        input.focus();
        resultEl.innerHTML = `
          <article class="result-card is-error">
            <div class="result-header">
              <span class="status-badge invalid">✕ Input Error</span>
              <span class="code-chip">Luhn Mod-10</span>
            </div>
            <p style="margin: 0; font-weight: 600;">${window.Digitora.escapeHtml(check.message)}</p>
          </article>
        `;
        return;
      }

      window.Digitora.setFieldError(input, '');
      const data = await window.Digitora.postJson(
        '/api/validate/card',
        { number: check.value },
        { loadingEl, submitBtn }
      );
      renderResult(data);
    });
  });
})();
