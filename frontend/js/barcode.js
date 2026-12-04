(() => {
  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('barcode-form');
    const input = document.getElementById('barcode-input');
    const submitBtn = document.getElementById('barcode-submit');
    const clearBtn = document.getElementById('barcode-clear');
    const loadingEl = document.getElementById('barcode-loading');
    const resultEl = document.getElementById('barcode-result');

    function selectedFormat() {
      const checked = form.querySelector('input[name="format"]:checked');
      return checked ? checked.value : 'ean13';
    }

    function setSelectedFormat(fmt) {
      const radio = form.querySelector(`input[name="format"][value="${fmt}"]`);
      if (radio) radio.checked = true;
    }

    function renderResult(data) {
      const { escapeHtml, renderBreakdownTable } = window.Digitora;
      const isValid = Boolean(data.valid);
      const cardClass = isValid ? 'is-success' : 'is-error';
      const badgeClass = isValid ? 'valid' : 'invalid';
      const badgeText = isValid ? '✓ Valid Barcode' : `✕ ${data.status === 'invalid_check_digit' ? 'Invalid Check Digit' : 'Validation Failed'}`;

      let comparisonHtml = '';
      if (data.entered_check_digit !== undefined && data.expected_check_digit !== undefined) {
        comparisonHtml = `
          <div class="compare-grid">
            <div class="compare-box">
              <span class="label">Payload Digits</span>
              <span class="digits">${escapeHtml(data.payload)}</span>
            </div>
            <div class="compare-box">
              <span class="label">Entered vs Expected Check Digit</span>
              <span class="digits">${escapeHtml(data.entered_check_digit)} vs ${escapeHtml(data.expected_check_digit)}</span>
            </div>
          </div>
        `;
      }

      resultEl.innerHTML = `
        <article class="result-card ${cardClass}">
          <div class="result-header">
            <span class="status-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
            <span class="code-chip">${escapeHtml(data.format || selectedFormat().toUpperCase())}</span>
          </div>
          <p style="margin: 0 0 0.5rem; font-weight: 600;">${escapeHtml(data.message)}</p>
          ${comparisonHtml}
          ${renderBreakdownTable(data.breakdown)}
        </article>
      `;
      window.Digitora.announce(data.message);
    }

    // Validate on blur only after user interacted with the field
    let hasEdited = false;
    input.addEventListener('input', () => {
      hasEdited = true;
    });
    input.addEventListener('blur', () => {
      if (!hasEdited) return;
      const fmt = selectedFormat();
      const expectedLength = fmt === 'ean13' ? 13 : 12;
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter a sample barcode number.',
        exactLength: expectedLength,
      });
      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
      }
    });

    document.querySelectorAll('[data-preset-value]').forEach((btn) => {
      btn.addEventListener('click', () => {
        setSelectedFormat(btn.dataset.presetFormat);
        input.value = btn.dataset.presetValue;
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
      const fmt = selectedFormat();
      const expectedLength = fmt === 'ean13' ? 13 : 12;
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter a sample barcode number.',
        exactLength: expectedLength,
      });

      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
        input.focus();
        // Still record or show clear inline feedback; for wrong_length/invalid chars also reflect clearly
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
        '/api/validate/barcode',
        { number: check.value, format: fmt },
        { loadingEl, submitBtn }
      );
      renderResult(data);
    });
  });
})();
