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

class PersonalHealthCard extends HTMLElement {
  setConfig(config) {
    if (!config.person) throw new Error("Set 'person' to the name used at install.");
    this._config = config;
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
      (tiles[s.group] = tiles[s.group] || []).push({ label: s.label, value: s.value, unit: s.unit || "", device: s.device });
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
    const sections = GROUPS.filter(([g]) => tiles[g]).map(([g, title]) => {
      const devices = [...new Set(tiles[g].map((t) => t.device))];
      return `<div class="group g-${g}">
      <h3 class="gh">${icon(g)}<span>${title}</span>${devices.length === 1 ? `<small>${esc(devices[0])}</small>` : ""}</h3>
      <div class="grid">${tiles[g].map((t) => `
        <div class="tile"${devices.length > 1 ? ` title="${esc(t.device)}"` : ""}><div class="l">${esc(t.label)}</div>
        <div class="v">${show(g, t)}</div>
        ${devices.length > 1 ? `<div class="d">${esc(t.device)}</div>` : ""}</div>`).join("")}</div></div>`;
    }).join("");
    // Redraw only when something on this card changed, so animations do not restart every
    // time any other entity in Home Assistant updates.
    const sig = JSON.stringify([this._config, sections]);
    if (sig === this._sig) return;
    const first = !this._sig;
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
        .tile{transition:transform .15s}.tile:hover{transform:translateY(-2px)}
        @media (prefers-reduced-motion: reduce){.group,svg,.tile{animation:none!important;transition:none!important}}
      </style>
      <div class="wrap${first ? " first" : ""}"><h2>${esc(this._config.person)}</h2>
      ${sections ? `<div class="cols">${sections}</div>` : "No live health data yet. Check phone permissions."}</div></ha-card>`;
  }
}
customElements.define("personal-health-card", PersonalHealthCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "personal-health-card", name: "Personal Health", description: "Live health readings, unavailable ones hidden" });
