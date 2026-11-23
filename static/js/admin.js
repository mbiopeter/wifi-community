(() => {
  const shell = document.getElementById('appShell');
  const toggle = document.getElementById('sidebarToggle');
  if (shell && toggle) {
    if (localStorage.getItem('admin-sidebar-collapsed') === '1') shell.classList.add('is-collapsed');
    toggle.addEventListener('click', () => {
      shell.classList.toggle('is-collapsed');
      localStorage.setItem('admin-sidebar-collapsed', shell.classList.contains('is-collapsed') ? '1' : '0');
    });
  }
  const date = document.getElementById('currentDate');
  if (date) date.textContent = new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }).format(new Date());

  document.querySelectorAll('.table-wrap table').forEach((table) => {
    const body = table.tBodies[0];
    if (!body) return;
    const rows = Array.from(body.rows).filter((row) => !row.querySelector('[colspan]'));
    if (!rows.length) return;
    const statusIndex = Array.from(table.tHead?.rows[0]?.cells || []).findIndex((cell) => /status|connection/i.test(cell.innerText));
    const statusCellFor = (row) => row.querySelector('.badge')?.closest('td') || (statusIndex >= 0 ? row.cells[statusIndex] : null);
    const wrap = table.closest('.table-wrap');
    const tools = document.createElement('div');
    tools.className = 'table-tools';
    tools.innerHTML = '<label class="table-search"><span>⌕</span><input type="search" placeholder="Filter this table…" aria-label="Filter table"></label><label class="table-status-filter"><span>Status</span><select aria-label="Filter by status"><option value="">All records</option></select></label><span class="table-count"></span>';
    wrap.parentNode.insertBefore(tools, wrap);
    const statusSelect = tools.querySelector('select');
    const statusValues = new Set();
    rows.forEach((row) => {
      const statusCell = statusCellFor(row);
      const value = statusCell?.innerText.trim().toLowerCase();
      if (value && value.length < 32 && !value.includes('kes')) statusValues.add(value);
    });
    [...statusValues].sort().forEach((value) => {
      const option = document.createElement('option'); option.value = value; option.textContent = value[0].toUpperCase() + value.slice(1); statusSelect.append(option);
    });
    if (!statusValues.size || statusIndex < 0 && !rows.some((row) => row.querySelector('.badge'))) tools.querySelector('.table-status-filter').hidden = true;
    const pager = document.createElement('div'); pager.className = 'table-pager'; pager.innerHTML = '<span class="pager-summary"></span><div class="pager-actions"><label>Rows <select class="page-size"><option>10</option><option>25</option><option>50</option></select></label><button type="button" class="pager-button previous">←</button><button type="button" class="pager-button next">→</button></div>';
    wrap.parentNode.insertBefore(pager, wrap.nextSibling);
    const search = tools.querySelector('input'); const count = tools.querySelector('.table-count');
    const summary = pager.querySelector('.pager-summary'); const sizeSelect = pager.querySelector('.page-size');
    let page = 1;
    const render = () => {
      const term = search.value.trim().toLowerCase(); const status = statusSelect.value;
      const filtered = rows.filter((row) => {
        const matchesText = !term || row.innerText.toLowerCase().includes(term);
        const statusCell = statusCellFor(row);
        const matchesStatus = !status || statusCell?.innerText.trim().toLowerCase() === status;
        return matchesText && matchesStatus;
      });
      const size = Number(sizeSelect.value); const pages = Math.max(1, Math.ceil(filtered.length / size)); page = Math.min(page, pages);
      rows.forEach((row) => { row.hidden = true; });
      filtered.slice((page - 1) * size, page * size).forEach((row) => { row.hidden = false; });
      const start = filtered.length ? (page - 1) * size + 1 : 0; const end = Math.min(page * size, filtered.length);
      count.textContent = `${filtered.length} records`; summary.textContent = `Showing ${start}–${end} of ${filtered.length}`;
      pager.querySelector('.previous').disabled = page <= 1; pager.querySelector('.next').disabled = page >= pages;
    };
    search.addEventListener('input', () => { page = 1; render(); }); statusSelect.addEventListener('change', () => { page = 1; render(); });
    sizeSelect.addEventListener('change', () => { page = 1; render(); });
    pager.querySelector('.previous').addEventListener('click', () => { page--; render(); }); pager.querySelector('.next').addEventListener('click', () => { page++; render(); });
    render();
  });

  const analytics = window.adminAnalytics;
  if (!analytics || typeof Chart === 'undefined') return;
  const revenueCanvas = document.getElementById('revenueChart');
  if (revenueCanvas) {
    const days = Array.from({ length: 7 }, (_, index) => { const d = new Date(); d.setDate(d.getDate() - (6 - index)); return d.toISOString().slice(0, 10); });
    const map = new Map(analytics.daily.map((item) => [item.day, Number(item.revenue)]));
    new Chart(revenueCanvas, { type: 'line', data: { labels: days.map((day) => new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(new Date(`${day}T12:00:00`))), datasets: [{ data: days.map((day) => map.get(day) || 0), borderColor: '#5268e8', backgroundColor: 'rgba(82,104,232,.12)', fill: true, tension: .38, pointRadius: 3, pointHoverRadius: 5, pointBackgroundColor: '#fff', pointBorderWidth: 2 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => ` KES ${ctx.parsed.y.toLocaleString()}` } } }, scales: { x: { grid: { display: false }, border: { display: false }, ticks: { color: '#91a0b2' } }, y: { beginAtZero: true, grid: { color: '#edf0f5' }, border: { display: false }, ticks: { color: '#91a0b2', callback: (value) => `KES ${Number(value).toLocaleString()}` } } } } });
  }
  const passCanvas = document.getElementById('passChart');
  if (passCanvas) {
    const colors = ['#5268e8', '#3cbb91', '#f3ae55', '#ec7280', '#9aa8ba'];
    const labels = analytics.passMix.map((item) => item.status); const values = analytics.passMix.map((item) => Number(item.total));
    new Chart(passCanvas, { type: 'doughnut', data: { labels, datasets: [{ data: values, backgroundColor: colors, borderWidth: 0, hoverOffset: 5 }] }, options: { cutout: '72%', maintainAspectRatio: false, plugins: { legend: { display: false } } } });
    const legend = document.getElementById('passLegend');
    if (!labels.length) legend.innerHTML = '<span class="legend-empty">No subscriptions to display</span>';
    else legend.innerHTML = labels.map((label, i) => `<div><span><i style="background:${colors[i % colors.length]}"></i>${label}</span><strong>${values[i]}</strong></div>`).join('');
  }
})();
