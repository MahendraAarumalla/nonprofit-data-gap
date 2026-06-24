/* ============================================================================
   The Nonprofit Data Gap — generic day-page renderer.
   Each day/index.html calls NDGDay.render(N). It fetches data/processed/dayN.json
   and renders the dashboard; if that day isn't verified yet, it reads findings.json
   and renders a clear "in progress" state (no fabricated charts). Standalone-safe.
   ========================================================================== */
window.NDGDay = (function () {
  const TEAL = '#0F6E56', SLATE = '#94A3B8';

  const yfmt = (kind) =>
    kind === 'pct' ? (v => v + '%')
    : kind === 'num' ? (v => NDG.fmtNum(v))
    : (v => NDG.fmtUSDk(v));               // default: dollars

  function el(tag, cls, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }

  function hero(app, d, day) {
    const h = el('header', 'hero');
    const w = el('div', 'wrap');
    w.appendChild(el('div', 'eyebrow', `The Nonprofit Data Gap · Day ${day} of 10`));
    w.appendChild(el('h1', null, d.headline || d.title || `Day ${day}`));
    if (d.bignum) {
      const b = el('div', 'bignum', d.bignum + (d.bignum_unit ? ` <span class="unit">${d.bignum_unit}</span>` : ''));
      w.appendChild(b);
      if (d.bignum_label) w.appendChild(el('div', 'lede', d.bignum_label));
    }
    if (d.subhead) w.appendChild(el('p', 'lede', d.subhead));
    h.appendChild(w);
    app.appendChild(h);
  }

  function chartCard(app, d) {
    const c = d.chart;
    if (!c) return;
    const sec = el('section', null);
    const w = el('div', 'wrap reveal');
    const card = el('div', 'card lg');
    card.appendChild(el('div', 'chart-head',
      `<h3>${c.title || ''}</h3>`));
    // legend chips
    if ((c.series || []).length || c.labels) {
      const lg = el('div', 'legend');
      lg.innerHTML =
        `<span><i style="background:${TEAL}"></i>Mid-South metro</span>` +
        `<span><i style="background:${SLATE}"></i>National</span>`;
      card.appendChild(lg);
    }
    const box = el('div', 'chart-box');
    const canvas = document.createElement('canvas');
    canvas.id = c.id || 'day-chart';
    box.appendChild(canvas);
    card.appendChild(box);
    const src = el('div', null); src.id = 'src-' + canvas.id;
    card.appendChild(src);
    w.appendChild(card);
    sec.appendChild(w);
    app.appendChild(sec);

    NDG.lazyChart(canvas.id, () => {
      const fy = yfmt(c.yformat);
      if (c.type === 'line') {
        NDG.line(canvas.id, {
          labels: c.labels,
          series: c.series.map((s, i) => ({ label: s.label, data: s.data, color: s.color || (i ? SLATE : TEAL) })),
          yfmt: fy, ytitle: c.ytitle,
          tooltip: { label: ctx => `${ctx.dataset.label}: ${fy(ctx.parsed.y)}` },
        });
      } else if (c.type === 'scatter') {
        NDG.scatter(canvas.id, {
          series: c.series, xtitle: c.xtitle, ytitle: c.ytitle,
          xfmt: yfmt(c.xformat), yfmt: fy,
        });
      } else { // bar (default)
        NDG.bar(canvas.id, {
          labels: c.labels,
          series: c.series.map(s => ({ label: s.label, data: s.data, colors: s.colors, color: s.color || TEAL })),
          yfmt: fy, ytitle: c.ytitle, horizontal: c.horizontal,
          tooltip: { label: ctx => `${fy(ctx.parsed.y ?? ctx.parsed.x)}` },
        });
      }
      NDG.source('src-' + canvas.id, d.source || []);
    });
  }

  function notes(app, d) {
    if (!d.method && !(d.n)) return;
    const sec = el('section', null);
    const w = el('div', 'wrap reveal');
    if (d.n) {
      const parts = Object.entries(d.n).map(([k, v]) => `${k.replace('_', '-')}: n=${v}`);
      w.appendChild(el('p', 'lede', `<strong>Sample:</strong> ${parts.join(' · ')}`));
    }
    if (d.method) w.appendChild(el('div', 'method', `<strong>Methodology.</strong> ${d.method}`));
    sec.appendChild(w);
    app.appendChild(sec);
  }

  function footer(app, day) {
    const f = el('footer', null,
      `The Nonprofit Data Gap · Day ${day} of 10 · ` +
      `<a href="../">Back to index</a> · ` +
      `Public data only · No organization names · Economic-geography lens`);
    app.appendChild(f);
  }

  function todoState(app, finding, day) {
    hero(app, { headline: finding.title, subhead: 'Dashboard in progress.', }, day);
    const sec = el('section', null);
    const w = el('div', 'wrap reveal');
    w.appendChild(el('div', 'todo',
      `<strong>No number, no post.</strong> This day's figure isn't verified from a live ` +
      `public source yet, so nothing is shown rather than fabricated.<br><br>` +
      `<em>Build note:</em> ${finding.todo || ''}`));
    sec.appendChild(w);
    app.appendChild(sec);
    footer(app, day);
  }

  async function render(day) {
    const app = document.getElementById('app');
    try {
      const d = await NDG.loadData(`../data/processed/day${day}.json`);
      document.title = `Day ${day} — ${d.headline || 'The Nonprofit Data Gap'}`;
      hero(app, d, day);
      chartCard(app, d);
      notes(app, d);
      footer(app, day);
    } catch (e) {
      // not verified yet → read findings.json for the build note
      try {
        const f = await NDG.loadData('../findings.json');
        todoState(app, (f.days && f.days['day' + day]) || { title: `Day ${day}`, todo: '' }, day);
      } catch (_) {
        todoState(app, { title: `Day ${day}`, todo: 'Data not available.' }, day);
      }
    }
    NDG.revealOnScroll();
  }

  return { render };
})();
