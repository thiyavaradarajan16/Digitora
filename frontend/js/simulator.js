(() => {
  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('sim-form');
    const input = document.getElementById('sim-input');
    const posInput = document.getElementById('sim-position');
    const digitInput = document.getElementById('sim-digit');
    const submitBtn = document.getElementById('sim-submit');
    const clearBtn = document.getElementById('sim-clear');
    const loadingEl = document.getElementById('sim-loading');
    const resultEl = document.getElementById('sim-result');

    function selectedRadio(name, fallback) {
      const el = form.querySelector(`input[name="${name}"]:checked`);
      return el ? el.value : fallback;
    }

    function setRadio(name, value) {
      const el = form.querySelector(`input[name="${name}"][value="${value}"]`);
      if (el) el.checked = true;
    }

    function renderResult(data) {
      const { escapeHtml } = window.Digitora;

      if (!data.success) {
        resultEl.innerHTML = `
          <article class="result-card is-error">
            <div class="result-header">
              <span class="status-badge invalid">✕ Cannot Simulate</span>
              <span class="code-chip">${escapeHtml(data.format || selectedRadio('format', 'ean13').toUpperCase())}</span>
            </div>
            <p style="margin: 0; font-weight: 600;">${escapeHtml(data.message)}</p>
          </article>
        `;
        window.Digitora.announce(data.message);
        return;
      }

      const detected = Boolean(data.detected);
      const cardClass = detected ? 'is-success' : 'is-warning';
      const badgeClass = detected ? 'valid' : 'invalid';
      const badgeText = detected ? '✓ Mistake Detected by Validator' : '⚠ Mistake NOT Detected (Slipped Past Check)';

      resultEl.innerHTML = `
        <article class="result-card ${cardClass}">
          <div class="result-header">
            <span class="status-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
            <span class="code-chip">${escapeHtml(data.format)} • ${escapeHtml(data.mistake_label)}</span>
          </div>

          <p style="margin: 0 0 0.5rem; font-weight: 600;">${escapeHtml(data.message)}</p>

          <div class="compare-grid">
            <div class="compare-box">
              <span class="label">Original Valid Sample</span>
              <span class="digits">${escapeHtml(data.original_number)}</span>
            </div>
            <div class="compare-box">
              <span class="label">Modified Sample</span>
              <span class="digits">${escapeHtml(data.mutated_number)}</span>
            </div>
          </div>

          <p style="margin: 0.4rem 0 0; font-size: 0.9rem;">
            <strong>Controlled Change:</strong> ${escapeHtml(data.change_detail)}<br>
            <strong>Validator Outcome on Modified Sample:</strong>
            ${data.mutated_validation?.valid ? 'Passed check (Valid)' : 'Rejected (' + escapeHtml(data.mutated_validation?.status || 'invalid') + ')'}
          </p>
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
        emptyMessage: 'Required: please enter a valid starting sample number.',
      });
      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
      }
    });

    document.querySelectorAll('[data-sim-number]').forEach((btn) => {
      btn.addEventListener('click', () => {
        setRadio('format', btn.dataset.simFormat);
        setRadio('mistake_type', btn.dataset.simMistake);
        input.value = btn.dataset.simNumber;
        posInput.value = btn.dataset.simPos || '';
        digitInput.value = btn.dataset.simDigit || '';
        hasEdited = true;
        window.Digitora.setFieldError(input, '');
        form.requestSubmit();
      });
    });

    clearBtn.addEventListener('click', () => {
      input.value = '';
      posInput.value = '';
      digitInput.value = '';
      hasEdited = false;
      window.Digitora.setFieldError(input, '');
      resultEl.innerHTML = '';
      input.focus();
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fmt = selectedRadio('format', 'ean13');
      const mistakeType = selectedRadio('mistake_type', 'single_digit_change');
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter a valid starting sample number.',
      });

      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
        input.focus();
        resultEl.innerHTML = `
          <article class="result-card is-error">
            <div class="result-header">
              <span class="status-badge invalid">✕ Input Error</span>
              <span class="code-chip">${window.Digitora.escapeHtml(fmt.toUpperCase())}</span>
            </div>
            <p style="margin: 0; font-weight: 600;">${window.Digitora.escapeHtml(check.message)}</p>
          </article>
        `;
        return;
      }

      window.Digitora.setFieldError(input, '');
      const data = await window.Digitora.postJson(
        '/api/simulate',
        {
          number: check.value,
          format: fmt,
          mistake_type: mistakeType,
          position: posInput.value.trim() || null,
          new_digit: digitInput.value.trim() || null,
        },
        { loadingEl, submitBtn }
      );
      renderResult(data);
    });
  });
})();
