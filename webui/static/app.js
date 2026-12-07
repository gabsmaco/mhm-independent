'use strict';
// Local read-only UI. All text that comes from the database is inserted with textContent, never innerHTML.
const $ = (id) => document.getElementById(id);
const state = { origin: 'synthetic', items: [], sel: null, rows: [], recordId: null, token: 0 };

// ---------- helpers ----------
const fmt = (v) => (v === null || v === undefined || !Number.isFinite(v)) ? '—' : Number(v).toPrecision(4);
function setStatus(msg, isError) { const s = $('status'); s.textContent = msg; s.classList.toggle('error', !!isError); }
async function getJSON(path, params) {
  const q = new URLSearchParams(params); const r = await fetch(path + '?' + q.toString(), { headers: { Accept: 'application/json' } });
  let body = null; try { body = await r.json(); } catch (e) { /* non-JSON error body */ }
  if (!r.ok) throw new Error((body && body.error) || ('Erro HTTP ' + r.status));
  return body;
}
function niceTicks(lo, hi, n) {
  if (!(hi > lo)) return [lo];
  const raw = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag;
  const step = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag, out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
  return out;
}
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

// ---------- chart ----------
class Chart {
  // series: {x:[], y:[]} line | {x:[], lo:[], hi:[]} band | opts.marks(i)->'ok'|'warn'|'crit' for point markers
  constructor(canvas, readout, opts) {
    Object.assign(this, { canvas, readout, opts: opts || {}, data: null, view: null, full: null, cursor: 0, drag: null });
    this.ctx = canvas.getContext('2d');
    canvas.addEventListener('wheel', (e) => { e.preventDefault(); this.zoomAt(this.xAt(e), e.deltaY < 0 ? 0.8 : 1.25); }, { passive: false });
    canvas.addEventListener('pointerdown', (e) => { canvas.setPointerCapture(e.pointerId); this.drag = { x: e.clientX, v: { ...this.view }, moved: false }; });
    canvas.addEventListener('pointermove', (e) => this.onMove(e));
    canvas.addEventListener('pointerup', (e) => { const d = this.drag; this.drag = null; if (d && !d.moved && this.opts.onSelect) { this.setCursorX(this.xAt(e)); this.opts.onSelect(this.cursor); } });
    canvas.addEventListener('dblclick', () => this.reset());
    canvas.addEventListener('keydown', (e) => this.onKey(e));
    new ResizeObserver(() => this.draw()).observe(canvas);
  }
  set(data) {
    if (data && !data.x.length) data = null;   // empty series == no data (view/cursor logic needs at least one point)
    this.data = data; const x = data ? data.x : [];
    this.full = x.length ? { x0: x[0], x1: x[x.length - 1] } : null;
    if (this.full && this.full.x1 === this.full.x0) this.full = { x0: this.full.x0 - 1, x1: this.full.x1 + 1 };
    this.view = this.full ? { ...this.full } : null; this.cursor = data && data.cursor !== undefined ? data.cursor : Math.max(0, x.length - 1);
    this.canvas.setAttribute('aria-label', (this.opts.title || 'Gráfico') + (data ? ': ' + data.x.length + ' pontos, eixo x em ' + data.xlabel + ', eixo y em ' + data.ylabel : ': sem dados'));
    this.draw(); this.announce();
  }
  reset() { if (this.full) { this.view = { ...this.full }; this.draw(); } }
  xAt(e) { const r = this.canvas.getBoundingClientRect(), m = this.m(); const t = (e.clientX - r.left - m.l) / Math.max(1, r.width - m.l - m.r); return this.view.x0 + Math.min(1, Math.max(0, t)) * (this.view.x1 - this.view.x0); }
  m() { return { l: 64, r: 14, t: 10, b: 36 }; }
  zoomAt(xc, f) {
    if (!this.view) return; const { x0, x1 } = this.view, F = this.full; let w = (x1 - x0) * f; const min = (F.x1 - F.x0) / 5000;
    w = Math.min(F.x1 - F.x0, Math.max(min, w)); const t = (xc - x0) / (x1 - x0); let a = xc - t * w, b = a + w;
    if (a < F.x0) { a = F.x0; b = a + w; } if (b > F.x1) { b = F.x1; a = b - w; } this.view = { x0: a, x1: b }; this.draw();
  }
  onMove(e) {
    if (!this.data) return;
    if (this.drag) {
      const dx = e.clientX - this.drag.x; if (Math.abs(dx) > 4) this.drag.moved = true;
      if (this.drag.moved) { const r = this.canvas.getBoundingClientRect(), m = this.m(), v = this.drag.v, F = this.full, w = v.x1 - v.x0; let a = v.x0 - dx / Math.max(1, r.width - m.l - m.r) * w;
        a = Math.min(F.x1 - w, Math.max(F.x0, a)); this.view = { x0: a, x1: a + w }; this.draw(); return; }
    }
    this.setCursorX(this.xAt(e));
  }
  setCursorX(x) { const xs = this.data.x; let lo = 0, hi = xs.length - 1; while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (xs[mid] < x) lo = mid; else hi = mid; }
    this.cursor = Math.abs(xs[lo] - x) <= Math.abs(xs[hi] - x) ? lo : hi; this.draw(); this.announce(); }
  onKey(e) {
    if (!this.data) return; const n = this.data.x.length; let h = true;
    if (e.key === 'ArrowRight') this.cursor = Math.min(n - 1, this.cursor + (e.shiftKey ? 10 : 1));
    else if (e.key === 'ArrowLeft') this.cursor = Math.max(0, this.cursor - (e.shiftKey ? 10 : 1));
    else if (e.key === '+' || e.key === '=') this.zoomAt(this.data.x[this.cursor], 0.7);
    else if (e.key === '-') this.zoomAt(this.data.x[this.cursor], 1 / 0.7);
    else if (e.key === '0') this.reset();
    else if (e.key === 'Enter' && this.opts.onSelect) this.opts.onSelect(this.cursor);
    else h = false;
    if (h) { e.preventDefault(); const cx = this.data.x[this.cursor]; if (cx < this.view.x0 || cx > this.view.x1) { const w = this.view.x1 - this.view.x0; this.view = { x0: Math.max(this.full.x0, Math.min(cx - w / 2, this.full.x1 - w)), x1: 0 }; this.view.x1 = this.view.x0 + w; } this.draw(); this.announce(); }
  }
  announce() { this.readout.textContent = this.data && this.data.x.length ? (this.opts.describe ? this.opts.describe(this.data, this.cursor) : '') : ''; }
  draw() {
    const c = this.canvas, dpr = window.devicePixelRatio || 1, W = c.clientWidth, H = c.clientHeight; if (!W || !H) return;
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    const g = this.ctx; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    const text = css('--text'), muted = css('--muted'), grid = css('--grid'), line = css('--line'); g.font = '12px system-ui,sans-serif';
    if (!this.data || !this.data.x.length) { g.fillStyle = muted; g.fillText('Sem dados', 70, 30); return; }
    const d = this.data, m = this.m(), pw = W - m.l - m.r, ph = H - m.t - m.b, v = this.view;
    let ymin = Infinity, ymax = -Infinity; const vis = [];
    for (let i = 0; i < d.x.length; i++) if (d.x[i] >= v.x0 && d.x[i] <= v.x1) { vis.push(i); const lo = d.lo ? d.lo[i] : d.y[i], hi = d.hi ? d.hi[i] : d.y[i]; if (lo < ymin) ymin = lo; if (hi > ymax) ymax = hi; }
    for (const l of (d.hlines || [])) { if (l.y > ymax) ymax = l.y; if (l.y < ymin) ymin = l.y; }
    if (!vis.length) return; if (d.zero) ymin = Math.min(0, ymin); if (ymax === ymin) { ymax += 1; ymin -= 1; } const pad = (ymax - ymin) * 0.06; ymax += pad; if (!d.zero || ymin < 0) ymin -= pad;
    const X = (x) => m.l + (x - v.x0) / (v.x1 - v.x0) * pw, Y = (y) => m.t + (1 - (y - ymin) / (ymax - ymin)) * ph;
    g.strokeStyle = grid; g.fillStyle = muted; g.lineWidth = 1; g.textAlign = 'right'; g.textBaseline = 'middle';
    for (const t of niceTicks(ymin, ymax, 5)) { const y = Y(t); g.beginPath(); g.moveTo(m.l, y); g.lineTo(W - m.r, y); g.stroke(); g.fillText(fmt(t), m.l - 6, y); }
    g.textAlign = 'center'; g.textBaseline = 'top';
    for (const t of niceTicks(v.x0, v.x1, 6)) { const x = X(t); g.beginPath(); g.moveTo(x, m.t); g.lineTo(x, H - m.b); g.stroke(); g.fillText(fmt(t), x, H - m.b + 4); }
    g.fillStyle = text; g.fillText(d.xlabel, m.l + pw / 2, H - 16); g.save(); g.translate(12, m.t + ph / 2); g.rotate(-Math.PI / 2); g.fillText(d.ylabel, 0, 0); g.restore();
    g.save(); g.beginPath(); g.rect(m.l, m.t, pw, ph); g.clip();
    for (const l of (d.hlines || [])) { g.strokeStyle = css(l.color); g.setLineDash([6, 4]); g.lineWidth = 1.5; g.beginPath(); g.moveTo(m.l, Y(l.y)); g.lineTo(W - m.r, Y(l.y)); g.stroke(); g.setLineDash([]); g.fillStyle = css(l.color); g.textAlign = 'left'; g.fillText(l.label, m.l + 4, Y(l.y) - 12); }
    g.strokeStyle = line; g.lineWidth = 1.4; g.beginPath();
    if (d.lo) { for (const i of vis) { const x = X(d.x[i]); g.moveTo(x, Y(d.lo[i])); g.lineTo(x, Y(d.hi[i])); } } else { vis.forEach((i, k) => { const x = X(d.x[i]), y = Y(d.y[i]); if (k) g.lineTo(x, y); else g.moveTo(x, y); }); }
    g.stroke();
    if (this.opts.marks) for (const i of vis) this.marker(g, X(d.x[i]), Y(d.y[i]), this.opts.marks(i));
    const ci = this.cursor; if (ci < d.x.length && d.x[ci] >= v.x0 && d.x[ci] <= v.x1) { g.strokeStyle = text; g.lineWidth = 1; g.beginPath(); g.moveTo(X(d.x[ci]), m.t); g.lineTo(X(d.x[ci]), H - m.b); g.stroke(); }
    g.restore();
  }
  marker(g, x, y, kind) { // shape + colour, so state never depends on colour alone
    g.fillStyle = css(kind === 'crit' ? '--crit' : kind === 'warn' ? '--warn' : '--ok'); g.beginPath();
    if (kind === 'crit') g.rect(x - 5, y - 5, 10, 10); else if (kind === 'warn') { g.moveTo(x, y - 6); g.lineTo(x + 6, y + 5); g.lineTo(x - 6, y + 5); g.closePath(); } else g.arc(x, y, 4.5, 0, 2 * Math.PI);
    g.fill();
  }
}

// ---------- charts ----------
const ALARM_TXT = { NORMAL: 'normal', ATENCAO: 'atenção', CRITICO: 'crítico', NAO_CONFIGURADO: 'limites não configurados' };
const trendChart = new Chart($('c-trend'), $('r-trend'), {
  title: 'Tendência RMS',
  marks: (i) => ({ NORMAL: 'ok', ATENCAO: 'warn', CRITICO: 'crit' }[state.rows[i].alarm] || 'ok'),
  onSelect: (i) => { if (state.rows[i]) loadMeasurement(state.rows[i].id); },
  describe: (d, i) => { const r = state.rows[i]; return r ? 'Medição ' + (i + 1) + ' de ' + state.rows.length + ' · ' + r.timestamp + ' · RMS ' + fmt(r.rms) + ' ' + state.sel.unit + ' · estado: ' + (ALARM_TXT[r.alarm] || r.alarm) : ''; },
});
const waveChart = new Chart($('c-wave'), $('r-wave'), { title: 'Forma de onda', describe: (d, i) => 't = ' + fmt(d.x[i]) + ' s · mín ' + fmt(d.lo[i]) + ' · máx ' + fmt(d.hi[i]) + ' ' + d.unit });
const specChart = new Chart($('c-spec'), $('r-spec'), { title: 'Espectro', describe: (d, i) => 'f = ' + fmt(d.x[i]) + ' Hz · amplitude de pico ' + fmt(d.y[i]) + ' ' + d.unit + ' · janela ' + d.window });

// ---------- data flow ----------
function limits() {
  const w = $('warning').value.trim(), d = $('danger').value.trim(); if (!w && !d) return {};
  if (!w || !d) throw new Error('Informe os dois limites (atenção e crítico) ou nenhum.');
  const wn = Number(w), dn = Number(d); if (!(Number.isFinite(wn) && Number.isFinite(dn) && wn >= 0 && wn < dn)) throw new Error('Limites inválidos: 0 ≤ atenção < crítico.');
  return { warning: wn, danger: dn };
}
async function loadTree() {
  setStatus('Carregando ativos…'); const t = await getJSON('/api/tree', { origin: state.origin }); state.items = t.items;
  const badge = $('origin'); badge.textContent = state.origin === 'synthetic' ? 'DADOS SINTÉTICOS' : 'ORIGEM DECLARADA — NÃO VERIFICADA'; badge.classList.toggle('synthetic', state.origin === 'synthetic');
  renderTree(); state.sel = null; trendChart.set(null); waveChart.set(null); specChart.set(null); $('title').textContent = 'Selecione um ponto';
  setStatus(t.items.length ? t.items.length + ' pontos nesta origem. Escolha um na lista.' : 'Nenhuma medição nesta origem.');
  if (t.items.length) select(t.items[0]);
}
function renderTree() {
  const ul = $('tree'); ul.replaceChildren(); const byAsset = new Map();
  for (const it of state.items) { if (!byAsset.has(it.asset)) byAsset.set(it.asset, []); byAsset.get(it.asset).push(it); }
  for (const [asset, pts] of byAsset) {
    const li = document.createElement('li'); li.setAttribute('role', 'treeitem'); li.setAttribute('aria-expanded', 'true'); const h = document.createElement('strong'); h.textContent = asset; li.appendChild(h);
    const g = document.createElement('ul'); g.setAttribute('role', 'group');
    for (const it of pts) {
      const p = document.createElement('li'); p.setAttribute('role', 'none'); const b = document.createElement('button'); b.type = 'button'; b.className = 'node'; b.setAttribute('role', 'treeitem');
      b.setAttribute('aria-selected', 'false'); b.dataset.key = it.asset + '\u0000' + it.point + '\u0000' + it.unit;
      b.textContent = it.point + ' (' + it.unit + ') '; const s = document.createElement('small'); s.textContent = it.count + ' medições'; b.appendChild(s);
      b.addEventListener('click', () => select(it)); b.addEventListener('keydown', treeKeys); p.appendChild(b); g.appendChild(p);
    }
    li.appendChild(g); ul.appendChild(li);
  }
}
function treeKeys(e) {
  const nodes = [...document.querySelectorAll('#tree .node')], i = nodes.indexOf(e.currentTarget); let n = null;
  if (e.key === 'ArrowDown') n = nodes[Math.min(nodes.length - 1, i + 1)]; else if (e.key === 'ArrowUp') n = nodes[Math.max(0, i - 1)]; else if (e.key === 'Home') n = nodes[0]; else if (e.key === 'End') n = nodes[nodes.length - 1];
  if (n) { e.preventDefault(); n.focus(); }
}
async function select(it) {
  state.sel = it; const key = it.asset + '\u0000' + it.point + '\u0000' + it.unit;
  document.querySelectorAll('#tree .node').forEach((n) => n.setAttribute('aria-selected', String(n.dataset.key === key)));
  $('title').textContent = it.asset + ' / ' + it.point + ' / ' + it.unit; await loadTrend();
}
async function loadTrend() {
  if (!state.sel) return; const my = ++state.token;
  try {
    const lim = limits(); setStatus('Carregando tendência…');
    const t = await getJSON('/api/trend', { origin: state.origin, asset: state.sel.asset, point: state.sel.point, unit: state.sel.unit, ...lim });
    if (my !== state.token) return; state.rows = t.rows;
    const hl = t.limits ? [{ y: t.limits.warning, color: '--warn', label: 'atenção ' + fmt(t.limits.warning) }, { y: t.limits.danger, color: '--crit', label: 'crítico ' + fmt(t.limits.danger) }] : [];
    trendChart.set({ x: t.rows.map((_, i) => i + 1), y: t.rows.map((r) => r.rms), xlabel: 'Medição (ordem cronológica)', ylabel: 'RMS (' + state.sel.unit + ')', hlines: hl, zero: true });
    setStatus(t.rows.length + ' medições · origem: ' + (t.origin === 'synthetic' ? 'sintética' : 'declarada, não verificada') + (t.limits ? '' : ' · sem limites definidos'));
    if (t.rows.length) loadMeasurement(t.rows[t.rows.length - 1].id);
  } catch (e) { if (my === state.token) setStatus(e.message, true); }
}
async function loadMeasurement(id) {
  const my = ++state.token; state.recordId = id; setStatus('Carregando medição…');
  try {
    const [w, s] = await Promise.all([getJSON('/api/waveform', { origin: state.origin, id }), getJSON('/api/spectrum', { origin: state.origin, id, window: $('window').value })]);
    if (my !== state.token) return;
    waveChart.set({ x: w.t, lo: w.min, hi: w.max, unit: w.unit, xlabel: w.xlabel, ylabel: w.unit, cursor: 0 });
    specChart.set({ x: s.f, y: s.a, unit: s.unit, window: s.window, xlabel: 'Frequência (Hz)', ylabel: 'Amplitude de pico (' + s.unit + ')', zero: true, cursor: 0 });
    $('t-spec').textContent = 'Espectro — ' + s.label; $('n-spec').textContent = s.note + ' Resolução: ' + fmt(s.resolution_hz) + ' Hz.';
    setStatus('Medição ' + id + ' · ' + w.samples + ' amostras a ' + fmt(w.fs) + ' Hz · origem: ' + (w.origin === 'synthetic' ? 'sintética' : 'declarada, não verificada'));
  } catch (e) { if (my === state.token) setStatus(e.message, true); }
}

// ---------- controls ----------
$('origin-select').addEventListener('change', (e) => { state.origin = e.target.value; loadTree().catch((x) => setStatus(x.message, true)); });
$('window').addEventListener('change', () => { if (state.recordId !== null) loadMeasurement(state.recordId); });
for (const id of ['warning', 'danger']) $(id).addEventListener('change', loadTrend);
function applyTheme(t) { document.documentElement.dataset.theme = t; $('theme').textContent = t === 'dark' ? 'Tema claro' : 'Tema escuro'; $('theme').setAttribute('aria-pressed', String(t === 'dark')); [trendChart, waveChart, specChart].forEach((c) => c.draw()); }
$('theme').addEventListener('click', () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; applyTheme(t); try { localStorage.setItem('mhm-theme', t); } catch (e) { /* storage unavailable */ } });
let saved = null; try { saved = localStorage.getItem('mhm-theme'); } catch (e) { /* storage unavailable */ }
applyTheme(saved || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
loadTree().catch((e) => setStatus('Falha ao carregar: ' + e.message, true));
