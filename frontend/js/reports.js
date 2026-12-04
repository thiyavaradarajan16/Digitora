(() => {
  document.addEventListener('DOMContentLoaded', () => {
    const container = document.getElementById('reports-container');
    const filterSelect = document.getElementById('tool-filter');
    const clearBtn = document.getElementById('clear-history-btn');
    const statTotal = document.getElementById('stat-total');
    const statValid = document.getElementById('stat-valid');
    const statDetected = document.getElementById('stat-detected');
    const statUndetected = document.getElementById('stat-undetected');

    function formatTime(iso) {
      if (!iso) return '—';
      try {
        return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      } catch {
        return iso;
      }
    }

    function badgeFor(entry) {
      if (entry.outcome === 'Valid' || entry.outcome === 'Calculated' || entry.outcome === 'Detected') {
        return `<span class="status-badge valid">${window.Digitora.escapeHtml(entry.outcome)}</span>`;
      }
      return `<span class="status-badge invalid">${window.Digitora.escapeHtml(entry.outcome)}</span>`;
    }

    function render() {
      const { escapeHtml, getSessionHistory } = window.Digitora;
      const all = getSessionHistory();

      statTotal.textContent = String(all.length);
      statValid.textContent = String(all.filter((r) => r.outcome === 'Valid' || r.outcome === 'Calculated').length);
      statDetected.textContent = String(all.filter((r) => r.outcome === 'Invalid' || r.outcome === 'Detected').length);
      statUndetected.textContent = String(all.filter((r) => r.outcome === 'Not Detected').length);

      const selectedTool = filterSelect.value;
      const filtered = selectedTool === 'all' ? all : all.filter((r) => r.test_type === selectedTool);

      clearBtn.disabled = all.length === 0;

      if (!filtered.length) {
        container.innerHTML = `
          <div class="notice-box" role="status">
            <strong>No session reports ${selectedTool === 'all' ? 'yet' : 'for this filter'}.</strong>
            <p style="margin: 0.35rem 0 0;">Run a check in the <a href="/barcode.html">Barcode Validator</a>, <a href="/card.html">Card Validator</a>, <a href="/calculator.html">Calculator</a>, or <a href="/simulator.html">Error Simulator</a> to see results here.</p>
          </div>
        `;
        return;
      }

      const rows = filtered
        .map((entry) => {
          const sampleText = entry.mutated_sample
            ? `<code>${escapeHtml(entry.sample)}</code> → <code>${escapeHtml(entry.mutated_sample)}</code>`
            : `<code>${escapeHtml(entry.sample)}</code>`;
          const detectedCol = entry.detected === null || entry.detected === undefined
            ? '—'
            : (entry.detected ? 'Yes (Caught)' : 'No (Missed)');

          return `<tr>
            <td>${escapeHtml(formatTime(entry.timestamp))}</td>
            <td><strong>${escapeHtml(entry.test_type)}</strong></td>
            <td>${escapeHtml(entry.format)}</td>
            <td>${sampleText}</td>
            <td>${escapeHtml(entry.mistake_type || 'None')}</td>
            <td>${badgeFor(entry)}</td>
            <td>${escapeHtml(detectedCol)}</td>
            <td>${escapeHtml(entry.summary)}</td>
          </tr>`;
        })
        .join('');

      container.innerHTML = `
        <div class="table-scroll" tabindex="0" role="region" aria-label="Session validation history">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Test Type</th>
                <th>Format</th>
                <th>Sample</th>
                <th>Mistake Type</th>
                <th>Outcome</th>
                <th>Detected?</th>
                <th>Explanation</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      `;
    }

    filterSelect.addEventListener('change', render);

    clearBtn.addEventListener('click', () => {
      window.Digitora.clearSessionHistory();
      render();
      window.Digitora.announce('Session validation history cleared.');
    });

    render();
  });
})();
