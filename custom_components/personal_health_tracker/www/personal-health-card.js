/* Personal Health Tracker card. Shows only sensors that have a live value; hidden otherwise. */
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
    const prefix = `${this._config.person} `;
    const tiles = {};
    for (const [id, st] of Object.entries(hass.states)) {
      if (!id.startsWith("sensor.")) continue;
      const a = st.attributes;
      if (!a.group || !a.source_entity || !String(a.friendly_name || "").startsWith(prefix)) continue;
      if (st.state === "unavailable" || st.state === "unknown") continue;   // hide, never guess
      (tiles[a.group] = tiles[a.group] || []).push({
        label: a.friendly_name.slice(prefix.length), value: st.state,
        unit: a.unit_of_measurement || "", device: a.source_device,
      });
    }
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const sections = GROUPS.filter(([g]) => tiles[g]).map(([g, title]) => `
      <h3>${title}</h3>
      <div class="grid">${tiles[g].map((t) => `
        <div class="tile"><div class="l">${esc(t.label)}</div>
        <div class="v">${esc(t.value)} <span class="u">${esc(t.unit)}</span></div>
        <div class="d">${esc(t.device)}</div></div>`).join("")}</div>`).join("");
    this.innerHTML = `<ha-card header="${esc(this._config.person)}">
      <style>
        .wrap{padding:0 16px 16px} h3{margin:16px 0 8px;font-size:14px;opacity:.7;font-weight:600}
        .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
        .tile{border-radius:12px;padding:10px;background:var(--secondary-background-color)}
        .l{font-size:12px;opacity:.7}.v{font-size:22px;font-weight:600}.u{font-size:12px;font-weight:400;opacity:.7}
        .d{font-size:11px;opacity:.5}
      </style>
      <div class="wrap">${sections || "No live health data yet. Check phone permissions."}</div></ha-card>`;
  }
}
customElements.define("personal-health-card", PersonalHealthCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "personal-health-card", name: "Personal Health", description: "Live health readings, unavailable ones hidden" });
