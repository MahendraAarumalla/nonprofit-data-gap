/* ============================================================================
   The Nonprofit Data Gap — shared Chart.js helpers
   Requires Chart.js (CDN) loaded before this file.
   Exposes window.NDG with:
     - PALETTE / fonts
     - lazyChart(canvasId, builderFn)   IntersectionObserver lazy init
     - line(canvasId, cfg)              two-line mid-South vs national comparison
     - bar(canvasId, cfg)               grouped/simple bar
     - scatter(canvasId, cfg)           matched-pairs / per-capita scatter
     - destroy(canvasId)                destroy-before-redraw
     - source(elId, {label, url})       visible source-link footer renderer
     - dropdown(selectId, options, onChange)
     - revealOnScroll()                 scroll-reveal for .reveal elements
     - fmtUSD / fmtNum / fmtPct
   ========================================================================== */
window.NDG = (function () {
  const PALETTE = {
    midSouth: '#0F6E56',   // teal — the region under study
    national: '#94A3B8',   // slate — the benchmark
    south:    '#1A8C6A',
    accent:   '#D97706',
    grid:     'rgba(15,23,42,.07)',
    text:     '#475569',
  };
  const FONT = "'DM Sans', system-ui, sans-serif";

  // registry: one Chart instance per canvas id → destroy-before-redraw
  const registry = {};

  function destroy(id) {
    if (registry[id]) { registry[id].destroy(); delete registry[id]; }
  }

  // global Chart.js defaults (applied once Chart is present)
  function applyDefaults() {
    if (!window.Chart) return;
    Chart.defaults.font.family = FONT;
    Chart.defaults.font.size = 13;
    Chart.defaults.color = PALETTE.text;
    Chart.defaults.plugins.legend.display = false; // we render our own .legend chips
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    Chart.defaults.plugins.tooltip.titleFont = { family: FONT, weight: '600' };
    Chart.defaults.maintainAspectRatio = false;
    Chart.defaults.animation.duration = 700;
  }

  // ── lazy init: build the chart only when scrolled into view ──────────────
  function lazyChart(id, builder) {
    const el = document.getElementById(id);
    if (!el) return;
    const io = new IntersectionObserver((entries, obs) => {
      entries.forEach(e => {
        if (e.isIntersecting) { builder(); obs.unobserve(e.target); }
      });
    }, { rootMargin: '120px' });
    io.observe(el);
  }

  // ── two-line comparison (mid-South vs national over time/category) ───────
  function line(id, cfg) {
    destroy(id);
    const ctx = document.getElementById(id);
    if (!ctx) return;
    registry[id] = new Chart(ctx, {
      type: 'line',
      data: {
        labels: cfg.labels,
        datasets: (cfg.series || []).map(s => ({
          label: s.label,
          data: s.data,
          borderColor: s.color,
          backgroundColor: s.color,
          borderWidth: 2.5,
          tension: 0.25,
          pointRadius: 3,
          pointHoverRadius: 5,
          spanGaps: true,
        })),
      },
      options: {
        scales: {
          y: { beginAtZero: cfg.beginAtZero !== false, grid: { color: PALETTE.grid },
               ticks: { callback: cfg.yfmt || (v => v) }, title: cfg.ytitle ? { display: true, text: cfg.ytitle } : {} },
          x: { grid: { display: false } },
        },
        plugins: { tooltip: { callbacks: cfg.tooltip || {} } },
      },
    });
    return registry[id];
  }

  // ── bar (simple or grouped) ──────────────────────────────────────────────
  function bar(id, cfg) {
    destroy(id);
    const ctx = document.getElementById(id);
    if (!ctx) return;
    registry[id] = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: cfg.labels,
        datasets: (cfg.series || []).map(s => ({
          label: s.label, data: s.data,
          backgroundColor: s.colors || s.color, borderRadius: 6, maxBarThickness: 64,
        })),
      },
      options: {
        indexAxis: cfg.horizontal ? 'y' : 'x',
        scales: {
          y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: cfg.yfmt || (v => v) }, title: cfg.ytitle ? { display: true, text: cfg.ytitle } : {} },
          x: { grid: { display: false } },
        },
        plugins: { tooltip: { callbacks: cfg.tooltip || {} } },
      },
    });
    return registry[id];
  }

  // ── scatter (matched pairs / per-capita) ─────────────────────────────────
  function scatter(id, cfg) {
    destroy(id);
    const ctx = document.getElementById(id);
    if (!ctx) return;
    registry[id] = new Chart(ctx, {
      type: 'scatter',
      data: { datasets: (cfg.series || []).map(s => ({
        label: s.label, data: s.points, backgroundColor: s.color,
        pointRadius: s.radius || 5, pointHoverRadius: (s.radius || 5) + 2,
      })) },
      options: {
        scales: {
          x: { grid: { color: PALETTE.grid }, title: cfg.xtitle ? { display: true, text: cfg.xtitle } : {}, ticks: { callback: cfg.xfmt || (v => v) } },
          y: { grid: { color: PALETTE.grid }, title: cfg.ytitle ? { display: true, text: cfg.ytitle } : {}, ticks: { callback: cfg.yfmt || (v => v) } },
        },
        plugins: { tooltip: { callbacks: cfg.tooltip || {} } },
      },
    });
    return registry[id];
  }

  // ── source-link footer (every chart shows its source) ────────────────────
  function source(elId, src) {
    const el = document.getElementById(elId);
    if (!el) return;
    const list = Array.isArray(src) ? src : [src];
    el.className = 'source';
    el.innerHTML = 'Source: ' + list.map(s =>
      s.url ? `<a href="${s.url}" target="_blank" rel="noopener">${s.label}</a>` : s.label
    ).join(' · ');
  }

  // ── dropdown (category switcher) ─────────────────────────────────────────
  function dropdown(selectId, options, onChange) {
    const sel = document.getElementById(selectId);
    if (!sel) return;
    sel.innerHTML = options.map(o =>
      `<option value="${o.value}">${o.label}</option>`).join('');
    sel.addEventListener('change', () => onChange(sel.value));
    onChange(sel.value); // initial render
  }

  // ── scroll-reveal ────────────────────────────────────────────────────────
  function revealOnScroll() {
    const els = document.querySelectorAll('.reveal');
    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '-40px' });
    els.forEach(el => io.observe(el));
  }

  // ── formatters ───────────────────────────────────────────────────────────
  const fmtUSD = v => v == null ? '—' : '$' + Number(v).toLocaleString('en-US', { maximumFractionDigits: 0 });
  const fmtUSDk = v => {
    if (v == null) return '—';
    const n = Number(v);
    if (Math.abs(n) >= 1e9) return '$' + (n / 1e9).toFixed(1) + 'B';
    if (Math.abs(n) >= 1e6) return '$' + (n / 1e6).toFixed(1) + 'M';
    if (Math.abs(n) >= 1e3) return '$' + (n / 1e3).toFixed(0) + 'K';
    return '$' + n;
  };
  const fmtNum = v => v == null ? '—' : Number(v).toLocaleString('en-US');
  const fmtPct = (v, d = 1) => v == null ? '—' : Number(v).toFixed(d) + '%';

  // load a day's processed data and hand it to a renderer
  async function loadData(path) {
    const res = await fetch(path);
    if (!res.ok) throw new Error('Failed to load ' + path);
    return res.json();
  }

  applyDefaults();
  document.addEventListener('DOMContentLoaded', () => { applyDefaults(); revealOnScroll(); });

  return { PALETTE, FONT, lazyChart, line, bar, scatter, destroy, source, dropdown,
           revealOnScroll, fmtUSD, fmtUSDk, fmtNum, fmtPct, loadData };
})();
