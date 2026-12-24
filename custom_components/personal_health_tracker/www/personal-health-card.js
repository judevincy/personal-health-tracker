/* Personal Health Tracker card. Shows only sensors that have a live value; hidden otherwise. */
const ICON = {
  heart: ["#ef4f5f", "#a82233", '<path d="M12 21S3 15 3 9a4.5 4.5 0 0 1 9-1.5A4.5 4.5 0 0 1 21 9c0 6-9 12-9 12z" fill="#fff"/>'],
  breathing: ["#4aa3e8", "#1f6aa8", '<path d="M12 3v8M12 11c-3 0-6 3-6 7 0 2 2 3 4 2l2-3M12 11c3 0 6 3 6 7 0 2-2 3-4 2l-2-3" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/>'],
  sleep: ["#6b63d9", "#3e36a3", '<path d="M19 14.5A8 8 0 0 1 9.5 5a8 8 0 1 0 9.5 9.5z" fill="#fff"/>'],
  activity: ["#f59e42", "#c26a0f", '<path d="M13 3L5 14h6l-1 7 8-11h-6z" fill="#fff"/>'],
  body: ["#34c38f", "#1b8a63", '<circle cx="12" cy="6" r="2.5" fill="#fff"/><path d="M6 21l2-9h8l2 9M8 12l-2-3h12l-2 3" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>'],
  vitals: ["#a259f7", "#6a2fb8", '<path d="M3 12h4l2-6 4 12 2-6h6" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'],
};
const icon = (g) => {
  const [a, b, p] = ICON[g] || ICON.vitals;
  return `<svg viewBox="0 0 24 24" width="30" height="30" style="flex:none;filter:drop-shadow(0 2px 3px rgba(0,0,0,.25))"><defs><linearGradient id="i${g}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect x="0" y="0" width="24" height="24" rx="7" fill="url(#i${g})"/><g transform="translate(3.6 3.6) scale(.7)">${p}</g></svg>`;
};
const GROUPS = [
  ["heart", "Heart"], ["breathing", "Breathing"], ["sleep", "Sleep"],
  ["activity", "Activity"], ["body", "Body"], ["vitals", "Vitals"],
];

// Goal rings: [value metric, goal metric, ring title, colour]
const RINGS = [
  ["active_energy", "move_goal", "Move", "#ef4f5f"],
  ["exercise_time", "exercise_goal", "Exercise", "#34c38f"],
  ["stand_hours", "stand_goal", "Stand", "#4aa3e8"],
];
// Trend lines: metric -> days of history to draw
const TRENDS = { heart_rate: 1, sleep_duration: 7 };

const ring = (value, goal, title, colour, unit) => {
  const done = Math.max(0, Math.min(1, value / goal));
  const len = 2 * Math.PI * 24;
  return `<svg viewBox="0 0 60 60" width="64" height="64"><circle cx="30" cy="30" r="24" fill="none" stroke="${colour}" stroke-opacity=".18" stroke-width="7"/>
    <circle class="arc" cx="30" cy="30" r="24" fill="none" stroke="${colour}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${len * done} ${len}" transform="rotate(-90 30 30)" style="--len:${len}"/>
    <text x="30" y="34" text-anchor="middle" font-size="12" font-weight="600" fill="currentColor">${Math.round((value / goal) * 100)}%</text></svg>
    <div class="rl">${title}<br><span class="u">${Math.round(value)} / ${Math.round(goal)} ${unit}</span></div>`;
};

const spark = (points) => {
  if (!points || points.length < 2) return "";
  const xs = points.map((p) => p[0]), ys = points.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const line = points.map(([x, y]) => `${((x - x0) / (x1 - x0 || 1) * 100).toFixed(1)},${(22 - (y - y0) / (y1 - y0 || 1) * 20).toFixed(1)}`).join(" ");
  return `<svg class="spark" viewBox="0 0 100 24" preserveAspectRatio="none"><polyline points="${line}" fill="none" stroke="var(--primary-color,#03a9f4)" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`;
};

const ago = (iso) => {
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (!Number.isFinite(min)) return "";
  if (min < 1) return "Updated just now";
  if (min < 60) return `Updated ${min} min ago`;
  return `Updated ${Math.floor(min / 60)} h ago`;
};

class PersonalHealthCard extends HTMLElement {
  setConfig(config) {
    if (!config.person) throw new Error("Set 'person' to the name used at install.");
    this._config = config;
    this._hist = {};      // entity_id -> [[time, value], ...]
    this._asked = {};     // entity_id -> when history was last requested
    this._version = 0;
    this._sig = undefined;
  }
  // History comes from Home Assistant's recorder (how far back depends on its settings).
  async _loadHistory(entity, days) {
    if (!this._hass.callWS || Date.now() - (this._asked[entity] || 0) < 600000) return;
    this._asked[entity] = Date.now();
    try {
      const res = await this._hass.callWS({
        type: "history/history_during_period", entity_ids: [entity],
        start_time: new Date(Date.now() - days * 86400000).toISOString(),
        minimal_response: true, no_attributes: true,
      });
      this._hist[entity] = (res[entity] || [])
        .map((s) => [s.lu || s.lc, Number(s.s)])
        .filter(([t, v]) => t && Number.isFinite(v) && v > 0);
      this._version += 1;
      this.hass = this._hass;
    } catch (e) { /* no history: the tile simply has no trend line */ }
  }
  getCardSize() { return 6; }
  set hass(hass) {
    this._hass = hass;
    const tiles = {};
    // The "Health summary" sensor of this person lists the best original sensor per metric.
    const sum = hass.states[Object.keys(hass.states).find((id) => id.startsWith("sensor.") &&
      hass.states[id].attributes.sources && hass.states[id].attributes.friendly_name === `${this._config.person} Health summary`)];
    const sources = (sum && sum.attributes.sources) || {};
    const hide = this._config.hide || [];
    for (const [key, s] of Object.entries(sources)) {
      if (hide.includes(key)) continue;
      if (s.value === null || s.value === undefined || s.value === "") continue;   // hide, never guess
      (tiles[s.group] = tiles[s.group] || []).push({ key, entity: s.entity, label: s.label, value: s.value, unit: s.unit || "", device: s.device });
    }
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const fmt = (v) => (typeof v === "number" ? String(Math.round(v * 10) / 10) : v);
    // Sleep times arrive in minutes: show them as hours and minutes.
    const show = (g, t) => {
      if (g === "sleep" && t.unit === "min" && Number(t.value) >= 60) {
        const m = Math.round(Number(t.value));
        return `${Math.floor(m / 60)} <span class="u">h</span> ${m % 60} <span class="u">min</span>`;
      }
      return `${esc(fmt(t.value))} <span class="u">${esc(t.unit)}</span>`;
    };
    // Rings need both the value and its goal; those tiles are then not repeated below.
    const byKey = {};
    Object.values(tiles).flat().forEach((t) => { byKey[t.key] = t; });
    const rings = [];
    for (const [v, g, title, colour] of RINGS) {
      if (!byKey[v] || !byKey[g] || !(Number(byKey[g].value) > 0)) continue;
      rings.push(`<div class="ring" data-entity="${esc(byKey[v].entity)}">${ring(Number(byKey[v].value), Number(byKey[g].value), title, colour, esc(byKey[v].unit))}</div>`);
      for (const group of Object.keys(tiles)) tiles[group] = tiles[group].filter((t) => t.key !== v && t.key !== g);
    }
    for (const group of Object.keys(tiles)) if (!tiles[group].length) delete tiles[group];
    const last = Object.keys(hass.states).find((id) => id.startsWith("sensor.") &&
      hass.states[id].attributes.friendly_name === `${this._config.person} Last data received`);
    const updated = last ? ago(hass.states[last].state) : "";
    const sections = GROUPS.filter(([g]) => tiles[g]).map(([g, title]) => {
      const devices = [...new Set(tiles[g].map((t) => t.device))];
      return `<div class="group g-${g}">
      <h3 class="gh">${icon(g)}<span>${title}</span>${devices.length === 1 ? `<small>${esc(devices[0])}</small>` : ""}</h3>
      <div class="grid">${tiles[g].map((t) => `
        <div class="tile" data-entity="${esc(t.entity)}"${devices.length > 1 ? ` title="${esc(t.device)}"` : ""}><div class="l">${esc(t.label)}</div>
        <div class="v">${show(g, t)}</div>${TRENDS[t.key] ? spark(this._hist[t.entity]) : ""}
        ${devices.length > 1 ? `<div class="d">${esc(t.device)}</div>` : ""}</div>`).join("")}</div></div>`;
    }).join("");
    // Redraw only when something on this card changed, so animations do not restart every
    // time any other entity in Home Assistant updates.
    for (const t of Object.values(byKey)) if (TRENDS[t.key]) this._loadHistory(t.entity, TRENDS[t.key]);
    const sig = JSON.stringify([this._config, sections, rings, updated]);
    if (sig === this._sig) return;
    const first = this._sig === undefined || this._sig === null || !this._shown;
    this._shown = true;
    this._sig = sig;
    const bpm = Number((Object.values(sources).find((s) => s.label === "Heart rate") || {}).value);
    const beat = bpm > 30 && bpm < 220 ? (60 / bpm).toFixed(2) : "";
    // Groups flow into as many columns as the card is wide, so the card stays short.
    this.innerHTML = `<ha-card>
      <style>
        .wrap{padding:10px 12px 12px} h2{margin:0 0 6px;font-size:20px;font-weight:600}
        .cols{columns:230px;column-gap:14px} .group{break-inside:avoid;margin-bottom:10px}
        .gh{display:flex;align-items:center;gap:8px;margin:0 0 6px;font-size:14px;font-weight:600}
        .gh svg{width:22px;height:22px} .gh small{margin-left:auto;font-size:10px;font-weight:400;opacity:.5}
        .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}
        .tile{border-radius:10px;padding:5px 8px;background:var(--secondary-background-color)}
        .l{font-size:11px;opacity:.7;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .v{font-size:17px;font-weight:600;line-height:1.3}.u{font-size:11px;font-weight:400;opacity:.7}
        .d{font-size:10px;opacity:.5}
        .first .group{animation:rise .5s ease both}
        .first .group:nth-child(2){animation-delay:.08s}.first .group:nth-child(3){animation-delay:.16s}
        .first .group:nth-child(4){animation-delay:.24s}.first .group:nth-child(n+5){animation-delay:.32s}
        @keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
        ${beat ? `.g-heart svg{animation:beat ${beat}s ease-in-out infinite}` : ""}
        @keyframes beat{0%,40%,100%{transform:scale(1)}15%{transform:scale(1.18)}28%{transform:scale(1.04)}}
        header{display:flex;align-items:baseline;justify-content:space-between} header small{font-size:11px;opacity:.6}
        .rings{display:flex;flex-wrap:wrap;gap:18px;margin:0 0 10px}
        .ring{display:flex;align-items:center;gap:8px;cursor:pointer}.rl{font-size:13px;font-weight:600;line-height:1.3}
        .first .arc{animation:draw .9s ease-out both}@keyframes draw{from{stroke-dasharray:0 var(--len)}}
        .spark{display:block;width:100%;height:22px;margin-top:2px}
        .tile{cursor:pointer;transition:transform .15s}.tile:hover{transform:translateY(-2px)}
        @media (prefers-reduced-motion: reduce){.group,svg,.arc,.tile{animation:none!important;transition:none!important}}
      </style>
      <div class="wrap${first ? " first" : ""}"><header><h2>${esc(this._config.person)}</h2><small>${esc(updated)}</small></header>
      ${rings.length ? `<div class="rings">${rings.join("")}</div>` : ""}
      ${sections ? `<div class="cols">${sections}</div>` : rings.length ? "" : "No live health data yet. Check phone permissions."}</div></ha-card>`;
    // Tap a tile or ring to open the history of the original sensor.
    this.querySelectorAll("[data-entity]").forEach((el) => el.addEventListener("click", () => {
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: el.dataset.entity } }));
    }));
  }
}
customElements.define("personal-health-card", PersonalHealthCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "personal-health-card", name: "Personal Health", description: "Live health readings, unavailable ones hidden" });
