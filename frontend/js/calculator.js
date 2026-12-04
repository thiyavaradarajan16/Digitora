(() => {
  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('calc-form');
    const input = document.getElementById('calc-input');
    const submitBtn = document.getElementById('calc-submit');
    const clearBtn = document.getElementById('calc-clear');
    const loadingEl = document.getElementById('calc-loading');
    const resultEl = document.getElementById('calc-result');

    function selectedFormat() {
      const checked = form.querySelector('input[name="format"]:checked');
      return checked ? checked.value : 'ean13';
    }

    function setSelectedFormat(fmt) {
      const radio = form.querySelector(`input[name="format"][value="${fmt}"]`);
      if (radio) radio.checked = true;
    }

    function lengthOptionsFor(fmt) {
      if (fmt === 'ean13') return { exactLength: 12 };
      if (fmt === 'upca') return { exactLength: 11 };
      return { minLength: 1, maxLength: 18 };
    }

    async function copyText(text, btn, defaultLabel) {
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(text);
        } else {
          const temp = document.createElement('textarea');
          temp.value = text;
          temp.setAttribute('readonly', '');
          temp.style.position = 'absolute';
          temp.style.left = '-9999px';
          document.body.appendChild(temp);
          temp.select();
          document.execCommand('copy');
          temp.remove();
        }
        btn.textContent = 'Copied!';
        window.Digitora.announce(`Copied ${text} to clipboard.`);
        setTimeout(() => {
          btn.textContent = defaultLabel;
        }, 1600);
      } catch {
        btn.textContent = 'Copy unavailable';
        setTimeout(() => {
          btn.textContent = defaultLabel;
        }, 1600);
      }
    }

    function renderResult(data) {
      const { escapeHtml, renderBreakdownTable } = window.Digitora;
      if (!data.success) {
        resultEl.innerHTML = `
          <article class="result-card is-error">
            <div class="result-header">
              <span class="status-badge invalid">✕ Calculation Error</span>
              <span class="code-chip">${escapeHtml(data.format || selectedFormat().toUpperCase())}</span>
            </div>
            <p style="margin: 0; font-weight: 600;">${escapeHtml(data.message)}</p>
          </article>
        `;
        window.Digitora.announce(data.message);
        return;
      }

      resultEl.innerHTML = `
        <article class="result-card is-success">
          <div class="result-header">
            <span class="status-badge valid">✓ Check Digit Calculated</span>
            <span class="code-chip">${escapeHtml(data.format)}</span>
          </div>
          <p style="margin: 0 0 1rem; font-weight: 600;">${escapeHtml(data.message)}</p>

          <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; margin-block-end: 1rem;">
            <div>
              <div style="font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">Check Digit</div>
              <span class="big-digit-box">${escapeHtml(data.check_digit)}</span>
            </div>
            <div class="compare-box" style="flex: 1 1 220px;">
              <span class="label">Complete Valid Sample</span>
              <span class="digits">${escapeHtml(data.full_number)}</span>
            </div>
          </div>

          <div class="btn-row">
            <button type="button" id="copy-digit-btn" class="btn btn-secondary">Copy Check Digit</button>
            <button type="button" id="copy-full-btn" class="btn btn-primary">Copy Full Number</button>
          </div>

          ${renderBreakdownTable(data.breakdown)}
        </article>
      `;

      const copyDigitBtn = document.getElementById('copy-digit-btn');
      const copyFullBtn = document.getElementById('copy-full-btn');
      copyDigitBtn.addEventListener('click', () => copyText(data.check_digit, copyDigitBtn, 'Copy Check Digit'));
      copyFullBtn.addEventListener('click', () => copyText(data.full_number, copyFullBtn, 'Copy Full Number'));

      window.Digitora.announce(data.message);
    }

    let hasEdited = false;
    input.addEventListener('input', () => {
      hasEdited = true;
    });
    input.addEventListener('blur', () => {
      if (!hasEdited) return;
      const fmt = selectedFormat();
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter the digits before the check digit.',
        ...lengthOptionsFor(fmt),
      });
      if (!check.ok) {
        window.Digitora.setFieldError(input, check.message);
      }
    });

    document.querySelectorAll('[data-calc-value]').forEach((btn) => {
      btn.addEventListener('click', () => {
        setSelectedFormat(btn.dataset.calcFormat);
        input.value = btn.dataset.calcValue;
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
      const check = window.Digitora.checkDigitsInput(input.value, {
        emptyMessage: 'Required: please enter the digits before the check digit.',
        ...lengthOptionsFor(fmt),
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
        '/api/calculate',
        { number: check.value, format: fmt },
        { loadingEl, submitBtn }
      );
      renderResult(data);
    });
  });
})();
