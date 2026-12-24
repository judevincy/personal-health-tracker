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
  return `<svg class="spark" viewBox="0 0 100 24" preserveAspectRatio="none"><polyline points="${line}" fill="none" stroke="var(--accent,var(--primary-color,#03a9f4))" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`;
};

const ago = (iso) => {
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (!Number.isFinite(min)) return "";
  if (min < 1) return "Updated just now";
  if (min < 60) return `Updated ${min} min ago`;
  return `Updated ${Math.floor(min / 60)} h ago`;
};

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// The "Health summary" sensor of a person lists the best original sensor per metric.
// The person's name is an attribute, so renaming the device in Home Assistant breaks nothing.
const summaries = (hass) => Object.keys(hass.states)
  .filter((id) => id.startsWith("sensor.") && hass.states[id].attributes.sources && hass.states[id].attributes.person)
  .map((id) => ({ person: hass.states[id].attributes.person, sources: hass.states[id].attributes.sources }));
const sourcesFor = (hass, person) => (summaries(hass).find((p) => p.person === person) || {}).sources || {};

// Style options: [config key, editor label, [[value, label], ...]]. The first value is the default.
const STYLES = [
  ["look", "Look", [["soft", "Soft"], ["outline", "Outlined"], ["plain", "Plain"], ["bold", "Coloured"]]],
  ["size", "Size", [["normal", "Normal"], ["compact", "Compact"], ["large", "Large"]]],
  ["columns", "Columns", [["auto", "Fit the width"], ["1", "1"], ["2", "2"], ["3", "3"], ["4", "4"]]],
];
// Only known values reach the page; anything else falls back to the default.
const style = (config, key) => {
  const values = STYLES.find(([k]) => k === key)[2].map(([v]) => v);
  return values.includes(String(config[key])) ? String(config[key]) : values[0];
};
const colour = (v) => (/^#[0-9a-f]{6}$/i.test(v || "") ? v : "");

class PersonalHealthCard extends HTMLElement {
  static getConfigElement() { return document.createElement("personal-health-card-editor"); }
  static getStubConfig(hass) {
    const first = hass && summaries(hass)[0];
    return { person: first ? first.person : "" };
  }
  setConfig(config) {
    if (config.show !== undefined && !Array.isArray(config.show)) throw new Error("'show' must be a list.");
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
    const sources = sourcesFor(hass, this._config.person);
    // "show" is the user's own layout; without it everything live is shown automatically.
    const custom = this._config.show;
    const hide = custom ? [] : this._config.hide || [];
    for (const [key, s] of Object.entries(sources)) {
      if (hide.includes(key)) continue;
      if (s.value === null || s.value === undefined || s.value === "") continue;   // hide, never guess
      (tiles[s.group] = tiles[s.group] || []).push({ key, entity: s.entity, label: s.label, value: s.value, unit: s.unit || "", device: s.device });
    }
    const fmt = (v) => (typeof v === "number" ? String(Math.round(v * 10) / 10) : v);
    // Sleep times arrive in minutes: show them as hours and minutes.
    const show = (g, t) => {
      if (g === "sleep" && t.unit === "min" && Number(t.value) >= 60) {
        const m = Math.round(Number(t.value));
        return `${Math.floor(m / 60)} <span class="u">h</span> ${m % 60} <span class="u">min</span>`;
      }
      // Android sends sleep start and end as full timestamps: show the clock time.
      if (/^\d{4}-\d\d-\d\dT/.test(t.value) && !Number.isNaN(Date.parse(t.value))) {
        return esc(new Date(t.value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
      }
      return `${esc(fmt(t.value))} <span class="u">${esc(t.unit)}</span>`;
    };
    const byKey = {};
    Object.values(tiles).flat().forEach((t) => { byKey[t.key] = t; });
    const groupOf = {};
    for (const [g, list] of Object.entries(tiles)) list.forEach((t) => { groupOf[t.key] = g; });
    // Rings need both the value and its goal; without both there is no ring.
    const ringFor = ([v, g, title, colour]) => (!byKey[v] || !byKey[g] || !(Number(byKey[g].value) > 0)) ? "" :
      `<div class="ring" data-entity="${esc(byKey[v].entity)}">${ring(Number(byKey[v].value), Number(byKey[g].value), title, colour, esc(byKey[v].unit))}</div>`;
    const tile = (t, many) => `
        <div class="tile" data-entity="${esc(t.entity)}"${many ? ` title="${esc(t.device)}"` : ""}><div class="l">${esc(t.label)}</div>
        <div class="v">${show(groupOf[t.key], t)}</div>${TRENDS[t.key] && this._config.trends !== false ? spark(this._hist[t.entity]) : ""}
        ${many ? `<div class="d">${esc(t.device)}</div>` : ""}</div>`;
    const section = (g, title, list) => {
      const devices = [...new Set(list.map((t) => t.device))];
      return `<div class="group g-${g}" style="--tint:${ICON[g][0]}">
      <h3 class="gh">${this._config.icons === false ? "" : icon(g)}<span>${title}</span>${devices.length === 1 ? `<small>${esc(devices[0])}</small>` : ""}</h3>
      <div class="grid">${list.map((t) => tile(t, devices.length > 1)).join("")}</div></div>`;
    };
    const cols = (html) => `<div class="cols">${html}</div>`;
    const ringRow = (html) => `<div class="rings">${html}</div>`;
    let body = "";
    if (custom) {
      // Draw the blocks in the user's order. Neighbouring rings share a row, neighbouring
      // single items share a grid.
      let kind = null, run = "", blocks = "";
      const flushRun = () => {
        if (kind === "ring") { if (blocks) { body += cols(blocks); blocks = ""; } body += ringRow(run); }
        if (kind === "metric") blocks += `<div class="group single"><div class="grid">${run}</div></div>`;
        kind = null; run = "";
      };
      const add = (k, html) => {
        if (!html) return;               // no live value: left out, never guessed
        if (kind !== k) flushRun();
        kind = k; run += html;
      };
      for (const item of custom) {
        const [type, name] = String(item).split(":");
        if (type === "rings") add("ring", RINGS.map(ringFor).join(""));
        else if (type === "ring") add("ring", RINGS.filter((r) => r[0] === name).map(ringFor).join(""));
        else if (type === "group") {
          const title = (GROUPS.find(([g]) => g === name) || [])[1];
          if (tiles[name]) { flushRun(); blocks += section(name, title, tiles[name]); }
        } else if (byKey[type]) add("metric", tile(byKey[type], false));
      }
      flushRun();
      if (blocks) body += cols(blocks);
    } else {
      const rings = RINGS.map(ringFor).join("");
      // Values already shown as rings are not repeated as tiles.
      const used = new Set(RINGS.filter(ringFor).flatMap(([v, g]) => [v, g]));
      const sections = GROUPS.map(([g, title]) => {
        const list = (tiles[g] || []).filter((t) => !used.has(t.key));
        return list.length ? section(g, title, list) : "";
      }).join("");
      body = (rings ? ringRow(rings) : "") + (sections ? cols(sections) : "");
    }
    const last = Object.keys(hass.states).find((id) => id.startsWith("sensor.") &&
      hass.states[id].attributes.device_class === "timestamp" && hass.states[id].attributes.person === this._config.person);
    const updated = last ? ago(hass.states[last].state) : "";
    const title = this._config.title || this._config.person || "Health";
    const header = this._config.header === false ? "" : `<header><h2>${esc(title)}</h2><small>${esc(updated)}</small></header>`;
    const empty = !this._config.person ? "Choose a person in the card editor."
      : custom && Object.keys(byKey).length ? "Nothing chosen has a live value yet. Add items in the card editor."
      : "No live health data yet. Check phone permissions.";
    // Redraw only when something on this card changed, so animations do not restart every
    // time any other entity in Home Assistant updates.
    for (const t of Object.values(byKey)) if (TRENDS[t.key] && this._config.trends !== false) this._loadHistory(t.entity, TRENDS[t.key]);
    const sig = JSON.stringify([this._config, body, header]);
    if (sig === this._sig) return;
    const first = this._sig === undefined || this._sig === null || !this._shown;
    this._shown = true;
    this._sig = sig;
    const bpm = Number((Object.values(sources).find((s) => s.label === "Heart rate") || {}).value);
    const beat = bpm > 30 && bpm < 220 ? (60 / bpm).toFixed(2) : "";
    // Groups flow into as many columns as the card is wide, so the card stays short.
    const accent = colour(this._config.accent);
    const columns = style(this._config, "columns");
    const classes = `wrap look-${style(this._config, "look")} size-${style(this._config, "size")}${accent ? " tinted" : ""}${first ? " first" : ""}`;
    this.innerHTML = `<ha-card>
      <style>
        .wrap{padding:10px 12px 12px} h2{margin:0 0 6px;font-size:20px;font-weight:600}
        .cols{columns:230px;column-gap:14px} .group{break-inside:avoid;margin-bottom:10px}
        .gh{display:flex;align-items:center;gap:8px;margin:0 0 6px;font-size:14px;font-weight:600}
        .gh svg{width:22px;height:22px} .gh small{margin-left:auto;font-size:10px;font-weight:400;opacity:.5}
        .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}
        .tile{border-radius:10px;padding:5px 8px;background:var(--secondary-background-color)}
        .l{font-size:11px;opacity:.7;line-height:1.3}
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
        ${columns === "auto" ? "" : `.cols{columns:${columns}}`}
        .tinted h2{color:var(--accent)} .tinted .tile{background:color-mix(in srgb,var(--accent) 12%,transparent)}
        .look-outline .tile{background:transparent;border:1px solid var(--accent,var(--divider-color,#ccc))}
        .look-plain .tile{background:transparent;padding-left:0;padding-right:0}
        .look-bold .tile{background:color-mix(in srgb,var(--accent,var(--tint,#03a9f4)) 18%,transparent);border-left:3px solid var(--accent,var(--tint,#03a9f4))}
        .size-compact .l{font-size:10px}.size-compact .v{font-size:14px}.size-compact .tile{padding-top:2px;padding-bottom:2px}
        .size-compact .spark{height:14px}
        .size-large .l{font-size:13px}.size-large .v{font-size:25px}.size-large .u{font-size:13px}.size-large .tile{padding-top:9px;padding-bottom:9px}
        .size-large .gh{font-size:17px}.size-large .spark{height:32px}
        @media (prefers-reduced-motion: reduce){.group,svg,.arc,.tile{animation:none!important;transition:none!important}}
      </style>
      <div class="${classes}"${accent ? ` style="--accent:${accent}"` : ""}>${header}
      ${body || esc(empty)}</div></ha-card>`;
    // Tap a tile or ring to open the history of the original sensor.
    this.querySelectorAll("[data-entity]").forEach((el) => el.addEventListener("click", () => {
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: el.dataset.entity } }));
    }));
  }
}
customElements.define("personal-health-card", PersonalHealthCard);

// Visual editor: pick a person, then add, reorder and remove what the card shows.
class PersonalHealthCardEditor extends HTMLElement {
  setConfig(config) { this._config = { ...config }; this._draw(); }
  set hass(hass) { this._hass = hass; this._draw(); }
  _change(patch) {
    const config = { ...this._config, ...patch };
    for (const [k, v] of Object.entries(config)) if (v === undefined) delete config[k];
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { bubbles: true, composed: true, detail: { config } }));
    this._draw();
  }
  _name(item, sources) {
    const [type, key] = String(item).split(":");
    if (type === "rings") return "All goal rings";
    if (type === "ring") return `${(RINGS.find((r) => r[0] === key) || [])[2] || key} ring`;
    if (type === "group") return `${(GROUPS.find(([g]) => g === key) || [])[1] || key} section`;
    return (sources[type] && sources[type].label) || type;
  }
  _live(item, sources) {
    const has = (k) => sources[k] && ![null, undefined, ""].includes(sources[k].value);
    const [type, key] = String(item).split(":");
    if (type === "rings") return RINGS.some(([v, g]) => has(v) && has(g));
    if (type === "ring") return RINGS.some(([v, g]) => v === key && has(v) && has(g));
    if (type === "group") return Object.keys(sources).some((k) => sources[k].group === key && has(k));
    return has(type);
  }
  // What the card shows on its own, used as the starting point for customising.
  _defaults(sources) {
    const rings = RINGS.filter(([v]) => this._live(`ring:${v}`, sources));
    return [...rings.map(([v]) => `ring:${v}`),
      ...GROUPS.map(([g]) => `group:${g}`).filter((i) => this._live(i, sources))];
  }
  _draw() {
    if (!this._hass || !this._config || this._dragging) return;
    const c = this._config;
    const people = summaries(this._hass).map((p) => p.person);
    if (c.person && !people.includes(c.person)) people.push(c.person);
    const sources = sourcesFor(this._hass, c.person);
    const items = c.show;
    const taken = new Set(items || []);
    const options = (list) => list.filter((i) => !taken.has(i) && this._live(i, sources))
      .map((i) => `<option value="${esc(i)}">${esc(this._name(i, sources))}</option>`).join("");
    const group = (label, html) => (html ? `<optgroup label="${esc(label)}">${html}</optgroup>` : "");
    const add = group("Goal rings", options(["rings", ...RINGS.map(([v]) => `ring:${v}`)])) +
      group("Whole sections", options(GROUPS.map(([g]) => `group:${g}`))) +
      GROUPS.map(([g, title]) => group(`${title} items`, options(Object.keys(sources).filter((k) => sources[k].group === g)))).join("");
    const sig = JSON.stringify([c, people, add, (items || []).map((i) => this._live(i, sources))]);
    if (sig === this._sig) return;       // keeps open menus and typing from being reset
    this._sig = sig;
    this.innerHTML = `<style>
        .ed{display:flex;flex-direction:column;gap:12px;font-size:14px}
        .ed label{display:flex;flex-direction:column;gap:4px;font-weight:500}
        .ed label.chk{flex-direction:row;align-items:center;gap:8px}
        .ed select,.ed input[type=text],.ed button{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--divider-color,#ccc);background:var(--card-background-color,#fff);color:var(--primary-text-color,#111)}
        .ed button{cursor:pointer}.ed button:disabled{opacity:.3;cursor:default}
        .ed ol{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
        .ed li{display:flex;align-items:center;gap:6px;border-radius:8px}.ed li span{flex:1}.ed small{opacity:.6}
        .ed .grip{flex:none;cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none;padding:8px 10px;opacity:.6;font-size:18px}
        .ed li.drag{background:var(--secondary-background-color,#eee);box-shadow:0 2px 8px #0003}
        .ed details{border:1px solid var(--divider-color,#ccc);border-radius:8px;padding:8px 10px}
        .ed summary{cursor:pointer;font-weight:500}.ed details>div{display:flex;flex-direction:column;gap:12px;margin-top:10px}
        .ed input[type=color]{width:56px;height:34px;padding:0;border:none;background:none}
        .ed .row{display:flex;align-items:center;gap:8px}
      </style>
      <div class="ed">
        <label>Person<select data-f="person">${c.person ? "" : '<option value="">Choose a person</option>'}${people.map((p) => `<option value="${esc(p)}"${p === c.person ? " selected" : ""}>${esc(p)}</option>`).join("")}</select></label>
        <label>Card title<input type="text" data-f="title" value="${esc(c.title || "")}" placeholder="${esc(c.person || "")}"></label>
        <label class="chk"><input type="checkbox" data-f="header"${c.header === false ? "" : " checked"}>Show title and update time</label>
        ${!items ? `<div>Showing everything that has live data.</div><button type="button" data-a="custom">Customise what is shown</button>` : `
        <div><small>Drag ≡ to reorder, or use the arrows.</small></div>
        <ol>${items.map((i, n) => `<li data-item="${esc(i)}"><b class="grip" title="Drag to reorder">≡</b><span>${esc(this._name(i, sources))}${this._live(i, sources) ? "" : " <small>(no live data now)</small>"}</span>
          <button type="button" data-a="up" data-n="${n}" title="Move up"${n === 0 ? " disabled" : ""}>↑</button>
          <button type="button" data-a="down" data-n="${n}" title="Move down"${n === items.length - 1 ? " disabled" : ""}>↓</button>
          <button type="button" data-a="remove" data-n="${n}" title="Remove">✕</button></li>`).join("")}</ol>
        <label>Add to card<select data-f="add"><option value="">Choose what to add</option>${add}</select></label>
        <button type="button" data-a="clear">Remove everything</button>
        <button type="button" data-a="auto">Back to automatic</button>`}
        <details${this._styleOpen ? " open" : ""}><summary>Style</summary><div>
          ${STYLES.map(([key, label, values]) => `<label>${label}<select data-s="${key}">${values.map(([v, t]) => `<option value="${v}"${style(c, key) === v ? " selected" : ""}>${t}</option>`).join("")}</select></label>`).join("")}
          <label>Accent colour<span class="row"><input type="color" data-f="accent" value="${colour(c.accent) || "#03a9f4"}">${colour(c.accent) ? '<button type="button" data-a="noaccent">Use theme colours</button>' : "<small>Using theme colours</small>"}</span></label>
          <label class="chk"><input type="checkbox" data-f="icons"${c.icons === false ? "" : " checked"}>Section icons</label>
          <label class="chk"><input type="checkbox" data-f="trends"${c.trends === false ? "" : " checked"}>Trend lines</label>
        </div></details>
      </div>`;
    const details = this.querySelector("details");
    details.addEventListener("toggle", () => { this._styleOpen = details.open; });
    this.querySelectorAll("[data-s]").forEach((el) => el.addEventListener("change", () => {
      const fallback = STYLES.find(([k]) => k === el.dataset.s)[2][0][0];
      this._change({ [el.dataset.s]: el.value === fallback ? undefined : el.value });
    }));
    this.querySelectorAll(".grip").forEach((grip) => grip.addEventListener("pointerdown", (e) => this._drag(e, grip)));
    this.querySelectorAll("[data-f]").forEach((el) => el.addEventListener("change", () => {
      const f = el.dataset.f;
      if (f === "person") this._change({ person: el.value });
      if (f === "title") this._change({ title: el.value.trim() || undefined });
      if (f === "header") this._change({ header: el.checked ? undefined : false });
      if (f === "accent") this._change({ accent: el.value });
      if (f === "icons" || f === "trends") this._change({ [f]: el.checked ? undefined : false });
      if (f === "add" && el.value) this._change({ show: [...(this._config.show || []), el.value] });
    }));
    this.querySelectorAll("[data-a]").forEach((el) => el.addEventListener("click", () => {
      const a = el.dataset.a, n = Number(el.dataset.n);
      if (a === "noaccent") return this._change({ accent: undefined });
      if (a === "custom") return this._change({ show: this._defaults(sources), hide: undefined });
      if (a === "auto") return this._change({ show: undefined });
      if (a === "clear") return this._change({ show: [] });
      const show = [...this._config.show];
      if (a === "remove") show.splice(n, 1);
      else { const m = a === "up" ? n - 1 : n + 1; [show[n], show[m]] = [show[m], show[n]]; }
      return this._change({ show });
    }));
  }
}
// Drag a row by its handle. Pointer events cover both mouse and touch.
PersonalHealthCardEditor.prototype._drag = function (event, grip) {
  event.preventDefault();
  const row = grip.closest("li"), list = row.parentElement;
  this._dragging = true;
  row.classList.add("drag");
  const move = (e) => {
    const next = [...list.children].find((li) => {
      if (li === row) return false;
      const box = li.getBoundingClientRect();
      return e.clientY < box.top + box.height / 2;
    });
    if ((next || null) !== row.nextElementSibling) list.insertBefore(row, next || null);
  };
  const end = () => {
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", end);
    window.removeEventListener("pointercancel", end);
    this._dragging = false;
    this._sig = undefined;               // rows were moved by hand: always redraw
    this._change({ show: [...list.children].map((li) => li.dataset.item) });
  };
  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", end);
  window.addEventListener("pointercancel", end);
};
customElements.define("personal-health-card-editor", PersonalHealthCardEditor);
window.customCards = window.customCards || [];
window.customCards.push({ type: "personal-health-card", name: "Personal Health", description: "Live health readings: choose what to show and in what order", preview: true });
