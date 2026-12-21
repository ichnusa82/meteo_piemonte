/*
 * Meteo Piemonte Card
 * Card Lovelace inclusa nell'integrazione meteo_piemonte (registrata automaticamente).
 *   type: custom:meteo-piemonte-card
 *   entity: weather.meteo_piemonte
 */
const CARD_VERSION = "1.9.5";

const COND_IT = {
  "clear-night": "Sereno",
  cloudy: "Nuvoloso",
  exceptional: "Eccezionale",
  fog: "Nebbia",
  hail: "Grandine",
  lightning: "Temporale",
  "lightning-rainy": "Temporale con pioggia",
  partlycloudy: "Poco nuvoloso",
  pouring: "Pioggia forte",
  rainy: "Pioggia",
  snowy: "Neve",
  "snowy-rainy": "Pioggia mista a neve",
  sunny: "Soleggiato",
  windy: "Ventoso",
  "windy-variant": "Ventoso",
};

const BG = {
  sunny: ["#2f80ed", "#56ccf2"],
  "clear-night": ["#0f2027", "#2c5364"],
  partlycloudy: ["#4b79a1", "#7fa7c9"],
  "partlycloudy-night": ["#141e30", "#35577d"],
  cloudy: ["#55647a", "#8593a6"],
  fog: ["#5c6875", "#8d99a4"],
  rainy: ["#34495e", "#5d7a94"],
  pouring: ["#232f3e", "#46586c"],
  snowy: ["#5a78a0", "#92abc8"],
  "snowy-rainy": ["#4f6782", "#91a8c2"],
  lightning: ["#232526", "#4b4f57"],
  "lightning-rainy": ["#1c1f26", "#414652"],
  hail: ["#4f6782", "#91a8c2"],
  windy: ["#3f6e8c", "#78a6c0"],
  "windy-variant": ["#3f6e8c", "#78a6c0"],
  exceptional: ["#8e2de2", "#4a00e0"],
};

const CARDINALS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO"];
const cardinal = (deg) => (deg == null || isNaN(deg) ? "" : CARDINALS[Math.round((deg % 360) / 22.5) % 16]);

// Indice UV (scala OMS)
const UV_LEVELS = [
  [3, "Basso", "#3ea72d"],
  [6, "Moderato", "#e8b400"],
  [8, "Alto", "#f18b00"],
  [11, "Molto alto", "#e53210"],
  [Infinity, "Estremo", "#b567a4"],
];
const uvLevel = (v) => (v == null || isNaN(v) ? null : UV_LEVELS.find(([lim]) => Number(v) < lim));
// Scala Beaufort (km/h) per descrivere il vento
const BEAUFORT = [
  [1, "Calma"], [6, "Bava di vento"], [12, "Brezza leggera"], [20, "Brezza tesa"], [29, "Vento moderato"],
  [39, "Vento teso"], [50, "Vento fresco"], [62, "Vento forte"], [75, "Burrasca"], [89, "Burrasca forte"],
  [103, "Tempesta"], [118, "Tempesta violenta"], [Infinity, "Uragano"],
];
const beaufort = (kmh) => (kmh == null || isNaN(kmh) ? "" : BEAUFORT.find(([lim]) => Number(kmh) < lim)[1]);
// Pollini
const POLLEN_NAMES = { grass: "Graminacee", birch: "Betulla", alder: "Ontano", olive: "Olivo", mugwort: "Artemisia", ragweed: "Ambrosia" };
const POLLEN_LEVEL = {
  assente: ["Assenti", "#9e9e9e"],
  basso: ["Bassi", "#3ea72d"],
  moderato: ["Moderati", "#e8b400"],
  alto: ["Alti", "#f18b00"],
  molto_alto: ["Molto alti", "#e53210"],
};

// Sensori dell'integrazione (translation_key -> ruolo)
const STATION_KEYS = ["temperature", "humidity", "rain_1h", "rain_24h", "hydrometric_level", "snow_height", "wind_speed", "wind_gust", "wind_direction"];

/* ------------------------------------------------------------------ icone SVG */

const SUN = (cx, cy, r, anim = true) => `
  <g class="${anim ? "spin" : ""}" style="transform-origin:${cx}px ${cy}px">
    ${[0, 45, 90, 135, 180, 225, 270, 315]
      .map((a) => {
        const rad = (a * Math.PI) / 180;
        const x1 = cx + Math.cos(rad) * (r + 5), y1 = cy + Math.sin(rad) * (r + 5);
        const x2 = cx + Math.cos(rad) * (r + 11), y2 = cy + Math.sin(rad) * (r + 11);
        return `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="#FFC93C" stroke-width="3.5" stroke-linecap="round"/>`;
      })
      .join("")}
  </g>
  <circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#mp-sun)"/>`;

const MOON = (cx, cy, r) => `
  <path d="M${cx + r * 0.35} ${cy - r} a${r} ${r} 0 1 0 ${r * 0.65} ${r * 1.55} a${r * 0.82} ${r * 0.82} 0 0 1 -${r * 0.65} -${r * 1.55}z"
    fill="#F6E7A8" transform="rotate(-15 ${cx} ${cy})"/>`;

const STARS = `<g class="twinkle"><circle cx="12" cy="14" r="1.3" fill="#fff"/><circle cx="52" cy="10" r="1" fill="#fff"/><circle cx="56" cy="30" r="1.2" fill="#fff"/></g>`;

const CLOUD = (dx, dy, s, fill = "url(#mp-cloud)", cls = "drift") => `
  <g class="${cls}"><path transform="translate(${dx} ${dy}) scale(${s})"
    d="M14 40h30a11 11 0 0 0 0-22a15 15 0 0 0-28.5-3.5A11.5 11.5 0 0 0 14 40z" fill="${fill}"/></g>`;

const DROPS = (n) =>
  Array.from({ length: n }, (_, i) => {
    const x = 20 + i * (24 / Math.max(n - 1, 1));
    return `<line class="drop" style="animation-delay:${(i * 0.27).toFixed(2)}s" x1="${x}" y1="46" x2="${x - 3}" y2="54" stroke="#5DB0FF" stroke-width="3" stroke-linecap="round"/>`;
  }).join("");

const FLAKES = (n, off = 0) =>
  Array.from({ length: n }, (_, i) => {
    const x = 20 + off + i * 12;
    return `<text class="flake" style="animation-delay:${(i * 0.4).toFixed(1)}s" x="${x}" y="56" font-size="11" fill="#7cc0ff" stroke="#3d8fd9" stroke-width="0.4" text-anchor="middle">❄</text>`;
  }).join("");

const BOLT = `<path class="bolt" d="M33 40 l-6 11h6l-4 10 11-14h-6l4-7z" fill="#FFD43B"/>`;
const FOG = `<g stroke="#e8eef4" stroke-width="3" stroke-linecap="round" class="fogl">
  <line x1="12" y1="46" x2="50" y2="46"/><line x1="18" y1="53" x2="56" y2="53"/><line x1="10" y1="60" x2="40" y2="60"/></g>`;
const WIND = `<g stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" class="drift">
  <path d="M8 26h30a7 7 0 1 0-7-7"/><path d="M8 36h40a7 7 0 1 1-7 7"/><path d="M8 46h22"/></g>`;

function iconSvg(cond, night = false, anim = true) {
  const dark = "url(#mp-cloud-dark)";
  let body;
  switch (cond) {
    case "sunny":
      body = night ? MOON(32, 32, 16) + STARS : SUN(32, 32, 14, anim);
      break;
    case "clear-night":
      body = MOON(32, 32, 16) + STARS;
      break;
    case "partlycloudy":
      body = (night ? MOON(24, 22, 12) : SUN(24, 22, 10, anim)) + CLOUD(6, 10, 1);
      break;
    case "cloudy":
      body = CLOUD(2, 2, 0.8, "url(#mp-cloud-grey)", "drift slow") + CLOUD(6, 10, 1);
      break;
    case "fog":
      body = CLOUD(4, -2, 0.9, "url(#mp-cloud-grey)") + FOG;
      break;
    case "rainy":
      body = CLOUD(4, -2, 1, dark) + DROPS(3);
      break;
    case "pouring":
      body = CLOUD(4, -2, 1, dark) + DROPS(5);
      break;
    case "snowy":
      body = CLOUD(4, -2, 1) + FLAKES(3);
      break;
    case "snowy-rainy":
      body = CLOUD(4, -2, 1, dark) + DROPS(2) + FLAKES(2, 6);
      break;
    case "hail":
      body = CLOUD(4, -2, 1, dark) + `<g fill="#fff">${[20, 30, 40].map((x, i) => `<circle class="drop" style="animation-delay:${i * 0.3}s" cx="${x}" cy="50" r="2.5"/>`).join("")}</g>`;
      break;
    case "lightning":
      body = CLOUD(4, -4, 1, dark) + BOLT;
      break;
    case "lightning-rainy":
      body = CLOUD(4, -4, 1, dark) + BOLT + DROPS(2);
      break;
    case "windy":
    case "windy-variant":
      body = WIND;
      break;
    default:
      body = CLOUD(4, 4, 1, "url(#mp-cloud-grey)");
  }
  return `<svg viewBox="0 0 64 64" class="wx ${anim ? "" : "still"}">${body}</svg>`;
}

const SVG_DEFS = `<svg width="0" height="0" style="position:absolute"><defs>
  <radialGradient id="mp-sun" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#FFF3A6"/><stop offset="1" stop-color="#FFB01F"/></radialGradient>
  <linearGradient id="mp-cloud" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#DCE6F2"/></linearGradient>
  <linearGradient id="mp-cloud-grey" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E3E9F0"/><stop offset="1" stop-color="#AEBACB"/></linearGradient>
  <linearGradient id="mp-cloud-dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C5CFDB"/><stop offset="1" stop-color="#7E8C9E"/></linearGradient>
</defs></svg>`;

/* ------------------------------------------------------------------ allerte / aria */

const ALERT_COLORS = { verde: "#43a047", gialla: "#f9d71c", arancione: "#fb8c00", rossa: "#e53935", non_valutato: "#9e9e9e" };
const ALERT_TEXT = { verde: "Verde", gialla: "Gialla", arancione: "Arancione", rossa: "Rossa", non_valutato: "Non valutato" };
const PHEN_IT = { idrogeologico: "Idrogeologico", idraulico: "Idraulico", temporali: "Temporali", neve: "Neve", valanghe: "Valanghe" };
const AQI_CAT = {
  buona: ["Buona", "#50f0e6"],
  discreta: ["Discreta", "#50ccaa"],
  moderata: ["Moderata", "#f0e641"],
  scadente: ["Scadente", "#ff5050"],
  molto_scadente: ["Molto scadente", "#960032"],
  pessima: ["Pessima", "#7d2181"],
};
// colori del testo (più scuri, leggibili anche su sfondo chiaro)
const AQI_TEXT = { buona: "#0a9e95", discreta: "#2e9e7e", moderata: "#a89a00", scadente: "#e53935", molto_scadente: "#b0003a", pessima: "#8e2a93" };
const AQI_SCALE = ["#50f0e6", "#50ccaa", "#f0e641", "#ff5050", "#960032", "#7d2181"];

/* ------------------------------------------------------------------ helpers */

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function fmt(v, dec = 0) {
  if (v == null || v === "" || isNaN(Number(v))) return "–";
  const out = Number(v).toLocaleString("it-IT", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  // evita "-0" per valori appena sotto zero
  return /^-0([,.]0*)?$/.test(out) ? out.slice(1) : out;
}

function timeHM(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
}

function fmtInt(v) {
  return v == null || isNaN(v) ? "–" : Math.round(Number(v)).toLocaleString("it-IT");
}

function sameDay(a, b) {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

function dayLabel(iso) {
  const d = new Date(iso);
  const now = new Date();
  const tomorrow = new Date(now.getTime() + 86400000);
  if (sameDay(d, now)) return "Oggi";
  if (sameDay(d, tomorrow)) return "Domani";
  const s = d.toLocaleDateString("it-IT", { weekday: "short", day: "numeric" });
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/* ------------------------------------------------------------------ radar */

// Radar-DPC (Dipartimento Protezione Civile), licenza CC BY-SA 4.0.
// Tile WebP pubbliche: <base>/<PROD>/<AAAA>/<MM>/<GG>/<HHMM UTC>/<z>/<x>/<y>/<prod>.webp (zoom max 7)
const DPC_TILES = "https://s3-prod-dpc-radar-webp-cache.s3.eu-south-1.amazonaws.com";
const DPC_LAST = "https://radar-api.protezionecivile.it/findLastProductByType?type=";
const DPC_WEB = "https://radar.protezionecivile.it/";
// RainViewer: API gratuita per uso personale, solo passato (2 h, un fotogramma ogni 10 min), zoom max 7,
// dal 2026 un solo schema colori ("Universal Blue", id 2). Attribuzione richiesta con link a rainviewer.com.
const RV_MAPS = "https://api.rainviewer.com/public/weather-maps.json";
const RV_WEB = "https://www.rainviewer.com/";
const RV_COLOR = 2;
const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas";
const ESRI_ROOT = "https://server.arcgisonline.com/ArcGIS/rest/services";
const RADAR_ZMAX = 7;
const STEP_MS = 5 * 60 * 1000;

const RADAR_LEGEND = {
  SRI: { title: "Intensità pioggia (mm/h)", stops: ["#9be7ff", "#3fa9f5", "#1e6bd6", "#22b14c", "#c8e632", "#ffd400", "#ff8c00", "#ff2a00", "#c4007a"], labels: ["debole", "moderata", "forte", "molto forte"] },
  RV: { title: "Intensità precipitazioni (RainViewer)", stops: ["#c9b98b", "#9ccef0", "#4aa6e8", "#1f6fd1", "#0d4aa6", "#ffe03a", "#ffa21f", "#ff4b1f", "#c4001f", "#ff9de6"], labels: ["debole", "moderata", "forte", "molto forte"] },
  VMI: { title: "Riflettività (dBZ)", stops: ["#9be7ff", "#3fa9f5", "#22b14c", "#c8e632", "#ffd400", "#ff8c00", "#ff2a00", "#c4007a", "#ffffff"], labels: ["debole", "moderata", "forte", "grandine"] },
};

// Le tile DPC non sono immagini colorate: il canale ROSSO contiene il valore (0-255 in scala lineare
// su 0-100 mm/h per SRI e 0-60 dBZ per VMI) e l'alfa è la maschera dell'area coperta dal radar.
// La card le colora da sola, come fa la web app della Protezione Civile.
const RADAR_SCALE = { SRI: 100, VMI: 60 };
const RADAR_STEPS = {
  SRI: [0.2, 0.5, 1, 2, 5, 10, 20, 40, 70], // mm/h, una soglia per ogni colore della legenda
  VMI: [10, 15, 20, 25, 30, 35, 40, 45, 55], // dBZ
};
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const _luts = {};
function radarLut(product) {
  if (_luts[product]) return _luts[product];
  const steps = RADAR_STEPS[product] || RADAR_STEPS.SRI;
  const stops = (RADAR_LEGEND[product] || RADAR_LEGEND.SRI).stops.map(hexRgb);
  const max = RADAR_SCALE[product] || 100;
  const lut = new Uint8ClampedArray(256 * 4);
  for (let r = 1; r < 256; r++) {
    const v = (r / 255) * max;
    let k = -1;
    for (let i = 0; i < steps.length; i++) if (v >= steps[i]) k = i;
    if (k < 0) continue;
    const c = stops[Math.min(k, stops.length - 1)];
    lut.set([c[0], c[1], c[2], k === 0 ? 170 : 215], r * 4);
  }
  return (_luts[product] = lut);
}

const lon2x = (lon, z) => ((lon + 180) / 360) * 256 * 2 ** z;
const lat2y = (lat, z) => {
  const r = (lat * Math.PI) / 180;
  return ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 256 * 2 ** z;
};
const pad = (n) => String(n).padStart(2, "0");
const dpcPath = (d) => `${d.getUTCFullYear()}/${pad(d.getUTCMonth() + 1)}/${pad(d.getUTCDate())}/${pad(d.getUTCHours())}${pad(d.getUTCMinutes())}`;

class RadarView {
  constructor(host) {
    this.host = host;
    this.el = document.createElement("div");
    this.el.className = "section radar";
    this.el.innerHTML = `
      <div class="sec-title">
        <span><ha-icon icon="mdi:radar"></ha-icon> Radar precipitazioni</span>
        <span class="muted rtime"></span>
      </div>
      <div class="rmap">
        <div class="rbase"></div>
        <div class="rframes"></div>
        <div class="rlabels-map"></div>
        <div class="rpin"><span></span></div>
        <a class="rlink" href="${DPC_WEB}" target="_blank" rel="noopener" title="Apri Radar-DPC">
          <ha-icon icon="mdi:open-in-new"></ha-icon></a>
        <div class="rmsg"></div>
      </div>
      <div class="rbar">
        <button class="rplay" title="Play/Pausa"><ha-icon icon="mdi:pause"></ha-icon></button>
        <input class="rslider" type="range" min="0" max="0" value="0">
      </div>
      <div class="rlegend"><div class="rgrad"></div><div class="rlabels"></div></div>
      <div class="note rsrc">Radar-DPC – Dipartimento Protezione Civile (CC BY-SA 4.0) · mappa © Esri, HERE, Garmin, © OpenStreetMap contributors</div>`;
    this.$ = (s) => this.el.querySelector(s);
    this.frames = [];
    this.idx = 0;
    this.playing = true;
    this.$(".rplay").addEventListener("click", () => this.toggle());
    this.$(".rslider").addEventListener("input", (e) => {
      this.pause();
      this.show(Number(e.target.value));
    });
    this._ro = new ResizeObserver(() => this._layout());
    this._ro.observe(this.$(".rmap"));
    this._io = new IntersectionObserver((ents) => {
      this.visible = ents.some((e) => e.isIntersecting);
      this._tick();
    });
    this._io.observe(this.$(".rmap")); // si ferma anche quando la tendina del radar è chiusa
  }

  configure({ lat, lon, zoom = 8, source = "rainviewer", product = "SRI", frames = 12, height = 240, dark = false }) {
    const key = [lat, lon, zoom, source, product, frames, height, dark].join("|");
    if (key === this._key) return;
    this._key = key;
    const rv = source !== "dpc";
    Object.assign(this, { lat, lon, zoom: Math.max(RADAR_ZMAX, Math.min(11, zoom)), source: rv ? "rainviewer" : "dpc", product, nframes: frames, dark });
    this._last = null;
    this._times = null;
    this.$(".rmap").style.height = `${height}px`;
    const link = this.$(".rlink");
    link.href = rv ? RV_WEB : DPC_WEB;
    link.title = rv ? "Apri RainViewer" : "Apri Radar-DPC";
    const lg = rv ? RADAR_LEGEND.RV : RADAR_LEGEND[product] || RADAR_LEGEND.SRI;
    this.$(".rgrad").style.background = `linear-gradient(90deg, ${lg.stops.join(",")})`;
    this.$(".rlabels").innerHTML = lg.labels.map((l) => `<span>${l}</span>`).join("");
    this.$(".rgrad").title = lg.title;
    this._layout(true);
    this._ensureToken().then(() => this._drawBase());
    this.refresh();
  }

  async refresh() {
    clearTimeout(this._refreshTimer);
    this._refreshTimer = setTimeout(() => this.refresh(), 5 * 60 * 1000);
    if (this.source === "rainviewer") return this._refreshRv();
    let last;
    try {
      const r = await fetch(DPC_LAST + this.product);
      const j = await r.json();
      last = new Date(j.lastProducts[0].time);
    } catch (e) {
      // API non raggiungibile: stima (dato disponibile con ~15 min di ritardo)
      last = new Date(Math.floor((Date.now() - 15 * 60 * 1000) / STEP_MS) * STEP_MS);
    }
    if (this._last && last.getTime() === this._last.getTime() && this.frames.length) return;
    this._last = last;
    const times = Array.from({ length: this.nframes }, (_, i) => new Date(last.getTime() - (this.nframes - 1 - i) * STEP_MS));
    this._buildFrames(times);
  }

  async _refreshRv() {
    let j;
    try {
      const r = await fetch(RV_MAPS);
      j = await r.json();
    } catch (e) {
      if (!this.frames.length) this.$(".rmsg").textContent = "RainViewer non raggiungibile";
      return;
    }
    const past = (j?.radar?.past || []).slice(-Math.max(1, this.nframes));
    if (!past.length) return;
    const lastT = past[past.length - 1].time * 1000;
    if (this._last && lastT === this._last.getTime() && this.frames.length) return;
    this._last = new Date(lastT);
    this._rvHost = j.host || "https://tilecache.rainviewer.com";
    this._rvPaths = new Map(past.map((f) => [f.time * 1000, f.path]));
    this._buildFrames(past.map((f) => new Date(f.time * 1000)));
  }

  _view() {
    const w = this.$(".rmap").clientWidth || 400;
    const h = this.$(".rmap").clientHeight || 240;
    const z = this.zoom;
    const cx = lon2x(this.lon, z), cy = lat2y(this.lat, z);
    return { w, h, z, left: cx - w / 2, top: cy - h / 2 };
  }

  _layout(force = false) {
    if (this.lat == null) return;
    const v = this._view();
    const sig = `${v.w}x${v.h}`;
    if (!force && sig === this._layoutSig) return;
    this._layoutSig = sig;
    this._drawBase();
    if (this._times) this._buildFrames(this._times);
  }

  /* ---- mappa di base ----
   * "ha":   OpenStreetMap tramite il proxy di Home Assistant (integrazione map_tiles, HA 2026.9+),
   *         nomi localizzati; token a rotazione dal websocket map_tiles/access_token.
   *         Mostrata invertita (scura) come fa la mappa di HA.
   * "esri": Esri Dark Gray Canvas, nessuna chiave; usata se il proxy di HA non c'è.
   * Il radar si fonde in modalità "lighten": serve una base scura.
   */
  setHass(hass, mapStyle) {
    this._hass = hass;
    const style = mapStyle || "auto";
    if (style !== this._mapStyle) {
      this._mapStyle = style;
      this._token = null;
      this._tokenFailed = false;
      if (this.lat != null) this._ensureToken().then(() => this._drawBase());
    }
  }

  _source() {
    if (this._mapStyle === "esri" || this._mapStyle === "terrain") return this._mapStyle;
    return this._token ? "ha" : "esri";
  }

  async _ensureToken(force = false) {
    if (this._mapStyle === "esri" || this._mapStyle === "terrain" || !this._hass?.callWS) return;
    if (!force && (this._token || this._tokenFailed)) return;
    try {
      const res = await this._hass.callWS({ type: "map_tiles/access_token" });
      const tok = typeof res === "string" ? res : res?.token || res?.access_token;
      if (!tok) throw new Error("token vuoto");
      this._token = tok;
      clearTimeout(this._tokenTimer);
      // HA ruota il token ogni 30 min (due validi alla volta): rinnovo ogni 20
      this._tokenTimer = setTimeout(() => this._ensureToken(true).then(() => this._drawBase()), 20 * 60 * 1000);
    } catch (e) {
      // HA senza integrazione map_tiles (< 2026.9): mappa Esri
      this._token = null;
      this._tokenFailed = true;
    }
  }

  _tileError(img) {
    // token scaduto: rinnova una volta, altrimenti passa a Esri
    if (this._source() === "ha" && !this._retrying) {
      this._retrying = true;
      this._ensureToken(true).then(() => {
        this._drawBase();
        setTimeout(() => (this._retrying = false), 10000);
      });
      return;
    }
    img.style.visibility = "hidden";
  }

  _drawBase() {
    if (this.lat == null) return;
    const v = this._view();
    const src = this._source();
    const url = (p) => (this._hass?.hassUrl ? this._hass.hassUrl(p) : p);
    const tiles = [];
    const labels = [];
    for (let tx = Math.floor(v.left / 256); tx <= Math.floor((v.left + v.w) / 256); tx++) {
      for (let ty = Math.floor(v.top / 256); ty <= Math.floor((v.top + v.h) / 256); ty++) {
        const pos = `left:${Math.round(tx * 256 - v.left)}px;top:${Math.round(ty * 256 - v.top)}px`;
        if (src === "ha") {
          tiles.push(`<img src="${url(`/api/map_tiles/raster/${v.z}/${tx}/${ty}.png?token=${encodeURIComponent(this._token)}`)}" style="${pos}" alt="">`);
        } else if (src === "terrain") {
          // immagine satellitare (terreno, rilievi, laghi) scurita, con confini e nomi delle località sopra
          tiles.push(`<img src="${ESRI_ROOT}/World_Imagery/MapServer/tile/${v.z}/${ty}/${tx}" style="${pos}" alt="">`);
          labels.push(`<img src="${ESRI_ROOT}/Reference/World_Boundaries_and_Places/MapServer/tile/${v.z}/${ty}/${tx}" style="${pos}" alt="">`);
        } else {
          tiles.push(`<img src="${ESRI}/World_Dark_Gray_Base/MapServer/tile/${v.z}/${ty}/${tx}" style="${pos}" alt="">`);
          labels.push(`<img src="${ESRI}/World_Dark_Gray_Reference/MapServer/tile/${v.z}/${ty}/${tx}" style="${pos}" alt="">`);
        }
      }
    }
    const base = this.$(".rbase");
    base.classList.toggle("ha", src === "ha");
    base.classList.toggle("terrain", src === "terrain");
    base.innerHTML = tiles.join("");
    base.querySelectorAll("img").forEach((i) => i.addEventListener("error", () => this._tileError(i), { once: true }));
    const lab = this.$(".rlabels-map");
    lab.innerHTML = labels.join("");
    lab.querySelectorAll("img").forEach((i) => i.addEventListener("error", () => (i.style.visibility = "hidden"), { once: true }));
    this._srcMap = src;
    this._srcText();
  }

  _srcText() {
    const src = this._srcMap;
    this.$(".rsrc").textContent =
      (this.source === "rainviewer" ? "Radar: RainViewer (rainviewer.com)" : "Radar-DPC – Dipartimento Protezione Civile (CC BY-SA 4.0)") +
      " · mappa " +
      (src === "ha"
        ? "© OpenStreetMap contributors (via Home Assistant)"
        : src === "terrain"
          ? "© Esri, Maxar, Earthstar Geographics, GIS User Community"
          : "© Esri, HERE, Garmin, © OpenStreetMap contributors");
  }

  _radarTiles(time) {
    const v = this._view();
    const s = 2 ** (v.z - RADAR_ZMAX);
    const size = 256 * s;
    const left = v.left / s, top = v.top / s;
    const rv = this.source === "rainviewer";
    const rvPath = rv ? this._rvPaths?.get(time.getTime()) : null;
    const path = dpcPath(time);
    const p = this.product, pl = p.toLowerCase();
    const out = [];
    for (let tx = Math.floor(left / 256); tx <= Math.floor((left + v.w / s) / 256); tx++) {
      for (let ty = Math.floor(top / 256); ty <= Math.floor((top + v.h / s) / 256); ty++) {
        out.push({
          src: rv
            ? `${this._rvHost}${rvPath}/256/${RADAR_ZMAX}/${tx}/${ty}/${RV_COLOR}/1_1.png`
            : `${DPC_TILES}/${p}/${path}/${RADAR_ZMAX}/${tx}/${ty}/${pl}.webp`,
          style: `left:${Math.round((tx * 256 - left) * s)}px;top:${Math.round((ty * 256 - top) * s)}px;width:${size + 1}px;height:${size + 1}px`,
        });
      }
    }
    return out;
  }

  _buildFrames(times) {
    this._times = times;
    const box = this.$(".rframes");
    box.innerHTML = "";
    this.frames = times.map((t) => {
      const layer = document.createElement("div");
      layer.className = "rframe";
      if (this.source === "rainviewer") {
        // le tile RainViewer sono già colorate e trasparenti dove non piove
        layer.innerHTML = this._radarTiles(t)
          .map((tl) => `<img src="${tl.src}" style="${tl.style}" alt="" onerror="this.style.visibility='hidden'">`)
          .join("");
        box.appendChild(layer);
        return { time: t, layer };
      }
      const lut = radarLut(this.product);
      for (const tl of this._radarTiles(t)) {
        const cv = document.createElement("canvas");
        cv.width = cv.height = 256;
        cv.setAttribute("style", tl.style);
        layer.appendChild(cv);
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.onload = () => {
          try {
            const ctx = cv.getContext("2d", { willReadFrequently: true });
            ctx.drawImage(img, 0, 0, 256, 256);
            const px = ctx.getImageData(0, 0, 256, 256);
            const d = px.data;
            for (let i = 0; i < d.length; i += 4) {
              const o = d[i + 3] ? d[i] * 4 : 0; // fuori dall'area radar: trasparente
              d[i] = lut[o];
              d[i + 1] = lut[o + 1];
              d[i + 2] = lut[o + 2];
              d[i + 3] = lut[o + 3];
            }
            ctx.putImageData(px, 0, 0);
          } catch (e) {
            cv.style.visibility = "hidden";
          }
        };
        img.onerror = () => (cv.style.visibility = "hidden");
        img.src = tl.src;
      }
      box.appendChild(layer);
      return { time: t, layer };
    });
    const sl = this.$(".rslider");
    sl.max = String(Math.max(this.frames.length - 1, 0));
    this.show(this.frames.length - 1);
    this.$(".rmsg").textContent = "";
    this._tick();
  }

  show(i) {
    if (!this.frames.length) return;
    this.idx = (i + this.frames.length) % this.frames.length;
    this.frames.forEach((f, k) => f.layer.classList.toggle("on", k === this.idx));
    const f = this.frames[this.idx];
    const isLast = this.idx === this.frames.length - 1;
    this.$(".rtime").textContent = `${f.time.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" })}${isLast ? " · ultimo" : ""}`;
    this.$(".rslider").value = String(this.idx);
  }

  toggle() {
    this.playing ? this.pause() : this.play();
  }

  play() {
    this.playing = true;
    this.$(".rplay ha-icon").setAttribute("icon", "mdi:pause");
    this._tick();
  }

  pause() {
    this.playing = false;
    this.$(".rplay ha-icon").setAttribute("icon", "mdi:play");
    clearTimeout(this._anim);
  }

  _tick() {
    clearTimeout(this._anim);
    if (!this.playing || !this.visible || this.frames.length < 2) return;
    const last = this.idx === this.frames.length - 1;
    this._anim = setTimeout(() => {
      this.show(this.idx + 1);
      this._tick();
    }, last ? 2200 : 550);
  }

  destroy() {
    clearTimeout(this._anim);
    clearTimeout(this._refreshTimer);
    clearTimeout(this._tokenTimer);
    this._ro.disconnect();
    this._io.disconnect();
  }
}

/* ------------------------------------------------------------------ sfondo animato */

// numeri pseudo-casuali ripetibili: le particelle restano ferme tra un aggiornamento e l'altro
function prand(seed) {
  let x = Math.sin(seed * 12.9898) * 43758.5453;
  return x - Math.floor(x);
}

function heroFx(cond, night) {
  const parts = [];
  const nClouds = { cloudy: 5, partlycloudy: 3, fog: 2, rainy: 4, pouring: 5, "lightning-rainy": 5, lightning: 4, "snowy-rainy": 4, snowy: 3, windy: 3, "windy-variant": 4 }[cond] || 0;
  const darkCl = ["rainy", "pouring", "lightning", "lightning-rainy", "snowy-rainy"].includes(cond);
  for (let i = 0; i < nClouds; i++) {
    const top = (-12 + prand(i + 1000) * 62).toFixed(1);
    const w = Math.round(150 + prand(i + 1100) * 140);
    const dur = Math.round((cond.startsWith("windy") ? 22 : 55) + prand(i + 1200) * 35);
    const delay = (-prand(i + 1300) * dur).toFixed(1);
    parts.push(`<i class="cl${darkCl ? " dk" : ""}" style="top:${top}%;width:${w}px;height:${Math.round(w * 0.42)}px;animation-duration:${dur}s;animation-delay:${delay}s"></i>`);
  }
  if (cond === "sunny" && !night) parts.push('<i class="glow"></i>');
  const rain = ["rainy", "pouring", "lightning-rainy", "snowy-rainy"].includes(cond);
  const snow = ["snowy", "snowy-rainy"].includes(cond);
  if (rain) {
    const n = cond === "pouring" ? 70 : cond === "snowy-rainy" ? 22 : 42;
    for (let i = 0; i < n; i++) {
      const left = (prand(i + 1) * 104 - 2).toFixed(1);
      const dur = (0.55 + prand(i + 50) * 0.45).toFixed(2);
      const delay = (-prand(i + 99) * 2).toFixed(2);
      const len = 10 + Math.round(prand(i + 7) * 12);
      parts.push(`<i class="drop" style="left:${left}%;height:${len}px;animation-duration:${dur}s;animation-delay:${delay}s"></i>`);
    }
  }
  if (snow) {
    const n = cond === "snowy" ? 46 : 22;
    for (let i = 0; i < n; i++) {
      const left = (prand(i + 200) * 100).toFixed(1);
      const size = (2 + prand(i + 300) * 4).toFixed(1);
      const dur = (5 + prand(i + 400) * 6).toFixed(1);
      const delay = (-prand(i + 500) * 10).toFixed(1);
      parts.push(`<i class="flake" style="left:${left}%;width:${size}px;height:${size}px;animation-duration:${dur}s;animation-delay:${delay}s"></i>`);
    }
  }
  if (cond === "fog") {
    for (let i = 0; i < 3; i++) parts.push(`<i class="fogband fb${i}"></i>`);
  }
  if (cond === "lightning" || cond === "lightning-rainy") parts.push('<i class="flash"></i>');
  if (cond === "clear-night" || (night && cond === "partlycloudy")) {
    for (let i = 0; i < 24; i++) {
      const left = (prand(i + 600) * 100).toFixed(1);
      const top = (prand(i + 700) * 70).toFixed(1);
      const delay = (-prand(i + 800) * 4).toFixed(1);
      parts.push(`<i class="star" style="left:${left}%;top:${top}%;animation-delay:${delay}s"></i>`);
    }
  }
  if (cond === "windy" || cond === "windy-variant") {
    for (let i = 0; i < 6; i++) {
      const top = (10 + prand(i + 900) * 70).toFixed(1);
      const delay = (-prand(i + 950) * 3).toFixed(1);
      parts.push(`<i class="gust" style="top:${top}%;animation-delay:${delay}s"></i>`);
    }
  }
  return parts.length ? `<div class="fx" aria-hidden="true">${parts.join("")}</div>` : "";
}

/* ------------------------------------------------------------------ sezioni */

// Sezioni disponibili, nell'ordine predefinito
const SECTIONS = ["current", "alert", "nowcast", "tomorrow", "hourly", "daily", "wind", "radar", "air", "station"];
const SECTION_LABELS = {
  current: "Meteo attuale",
  alert: "Allerta meteo ARPA",
  nowcast: "Pioggia in arrivo",
  tomorrow: "Previsione per domani",
  air: "Qualità dell'aria",
  hourly: "Prossime ore",
  daily: "Prossimi giorni",
  wind: "Vento, UV e zero termico",
  radar: "Radar",
  station: "Misure stazione ARPA",
};
// sezioni che si possono chiudere a tendina (il meteo attuale resta sempre aperto)
const COLLAPSIBLE = ["alert", "nowcast", "tomorrow", "hourly", "daily", "wind", "radar", "air", "station"];
const LEGACY_FLAGS = { hourly: "show_hourly", daily: "show_daily", radar: "show_radar", station: "show_station" };

function resolveSections(config) {
  let list = Array.isArray(config.sections) ? config.sections.filter((x) => SECTIONS.includes(x)) : SECTIONS.slice();
  list = [...new Set(list)];
  // compatibilità con le vecchie opzioni show_xxx: false
  return list.filter((sec) => !(LEGACY_FLAGS[sec] && config[LEGACY_FLAGS[sec]] === false));
}

/* ------------------------------------------------------------------ card */

class MeteoPiemonteCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("meteo-piemonte-card-editor");
  }

  static getStubConfig(hass) {
    const ent = Object.values(hass.entities || {}).find((e) => e.platform === "meteo_piemonte" && e.entity_id.startsWith("weather."));
    const any = Object.keys(hass.states).find((id) => id.startsWith("weather."));
    return { entity: ent ? ent.entity_id : any || "" };
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("Specifica un'entità weather (entity)");
    this._config = {
      sections: SECTIONS.slice(),
      hours: 24,
      hourly_chart: true,
      animated: true,
      radar_source: "rainviewer",
      radar_product: "SRI",
      radar_zoom: 8,
      radar_frames: 12,
      radar_height: 240,
      radar_map: "auto",
      ...config,
    };
    this._forecast = { daily: null, hourly: null };
    this._sig = null;
    this._loadCollapsed();
    if (this._hass) this._subscribe();
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || this._subEntity !== this._config?.entity) this._subscribe();
    const sig = this._signature();
    if (sig !== this._sig) {
      this._sig = sig;
      this._render();
    }
  }

  connectedCallback() {
    if (this._hass && !this._unsubs) this._subscribe();
    if (this._hass && this._config) {
      this._sig = null;
      this._render();
    }
  }

  disconnectedCallback() {
    this._unsubscribe();
    if (this._radar) {
      this._radar.destroy();
      this._radar = null;
    }
    this._skeleton = null;
  }

  getCardSize() {
    return 8;
  }

  _has(section) {
    return resolveSections(this._config || {}).includes(section);
  }

  /* ---- tendine: sezioni apribili/chiudibili, stato ricordato nel browser ---- */
  _storageKey() {
    return `meteo-piemonte-card:collapsed:${this._config.entity}`;
  }

  _loadCollapsed() {
    // stato salvato: { cfg: <collapsed della configurazione>, state: [sezioni chiuse] }
    // se nel frattempo la configurazione è cambiata, vale quella nuova
    const cfg = Array.isArray(this._config.collapsed) ? this._config.collapsed : [];
    let saved = null;
    try {
      saved = JSON.parse(window.localStorage.getItem(this._storageKey()) || "null");
    } catch (e) {
      saved = null;
    }
    const useSaved = saved && Array.isArray(saved.state) && JSON.stringify(saved.cfg || []) === JSON.stringify(cfg);
    const initial = useSaved ? saved.state : cfg;
    this._collapsed = new Set(initial.filter((x) => COLLAPSIBLE.includes(x)));
  }

  _saveCollapsed() {
    const cfg = Array.isArray(this._config.collapsed) ? this._config.collapsed : [];
    try {
      window.localStorage.setItem(this._storageKey(), JSON.stringify({ cfg, state: [...this._collapsed] }));
    } catch (e) {
      /* storage non disponibile: lo stato vale solo finché la pagina resta aperta */
    }
  }

  _toggleSection(sec) {
    if (!COLLAPSIBLE.includes(sec)) return;
    this._collapsed.has(sec) ? this._collapsed.delete(sec) : this._collapsed.add(sec);
    this._saveCollapsed();
    this._applyCollapse();
  }

  _applyCollapse() {
    if (!this._skeleton) return;
    for (const sec of COLLAPSIBLE) {
      const slot = this._skeleton.querySelector(`.s-${sec}`);
      if (!slot) continue;
      const title = slot.querySelector(".sec-title");
      if (title && !title.querySelector(".chev")) {
        const chev = document.createElement("ha-icon");
        chev.className = "chev";
        chev.setAttribute("icon", "mdi:chevron-up");
        title.appendChild(chev);
        title.setAttribute("role", "button");
        title.setAttribute("tabindex", "0");
      }
      const closed = this._collapsed.has(sec);
      slot.classList.toggle("collapsed", closed);
      if (title) title.setAttribute("aria-expanded", String(!closed));
    }
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _unsubscribe() {
    (this._unsubs || []).forEach((p) => Promise.resolve(p).then((u) => typeof u === "function" && u()).catch(() => {}));
    this._unsubs = null;
  }

  _subscribe() {
    if (!this._hass || !this._config || !this._hass.connection) return;
    this._unsubscribe();
    this._subEntity = this._config.entity;
    const types = [];
    if (this._has("daily") || this._has("current")) types.push("daily");
    if (this._has("hourly")) types.push("hourly");
    this._unsubs = types.map((t) =>
      this._hass.connection
        .subscribeMessage(
          (ev) => {
            this._forecast[t] = ev.forecast || [];
            this._sig = null;
            this._render();
          },
          { type: "weather/subscribe_forecast", forecast_type: t, entity_id: this._config.entity }
        )
        .catch((err) => console.warn("meteo-piemonte-card: forecast", t, err))
    );
  }

  /* sensori collegati (stesso dispositivo dell'entità weather) */
  _related() {
    const hass = this._hass;
    const out = {};
    const reg = hass.entities || {};
    const me = reg[this._config.entity];
    if (me && me.device_id) {
      for (const e of Object.values(reg)) {
        if (e.device_id !== me.device_id || !/^(binary_)?sensor\./.test(e.entity_id)) continue;
        const key = e.translation_key || STATION_KEYS.find((k) => e.entity_id.endsWith("_" + k));
        if (key) out[key] = e.entity_id;
      }
    }
    // override manuali da configurazione: sensors: { temperature: sensor.xxx }
    Object.assign(out, this._config.sensors || {});
    return out;
  }

  _signature() {
    const h = this._hass;
    if (!h || !this._config) return "";
    const ids = [this._config.entity, "sun.sun", ...Object.values(this._related())];
    return ids.map((id) => h.states[id]?.last_updated || "").join("|") + `|${!!h.themes?.darkMode}`;
  }

  _isNight(date) {
    const sun = this._hass?.states["sun.sun"];
    if (!date) return sun ? sun.state === "below_horizon" : false;
    if (!sun) {
      const h = date.getHours();
      return h < 7 || h >= 18;
    }
    const rise = new Date(sun.attributes.next_rising);
    const set = new Date(sun.attributes.next_setting);
    const mins = (d) => d.getHours() * 60 + d.getMinutes();
    const m = mins(date);
    return m < mins(rise) || m >= mins(set);
  }

  _moreInfo(entityId) {
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  _render() {
    if (!this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const st = hass?.states[this._config.entity];
    if (!hass || !st) {
      this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="warn">Entità non trovata: ${esc(this._config.entity)}</div></ha-card>`;
      return;
    }

    const a = st.attributes;
    const cond = st.state;
    const night = cond === "clear-night" || this._isNight(null);
    const bgKey = cond === "partlycloudy" && night ? "partlycloudy-night" : cond;
    const [c1, c2] = BG[bgKey] || BG.cloudy;
    const anim = this._config.animated !== false;
    const tu = a.temperature_unit || "°C";
    const ws = a.wind_speed_unit || "km/h";

    const daily = this._forecast.daily || [];
    const today = daily.find((d) => sameDay(new Date(d.datetime), new Date())) || daily[0];
    const rel = this._related();
    const sv = (k) => (rel[k] ? hass.states[rel[k]] : undefined);
    const name = this._config.name || a.friendly_name || "Meteo";

    /* ---------- header */
    const header = `
      <div class="hero" style="--c1:${c1};--c2:${c2}">
        ${anim ? heroFx(cond, night) : ""}
        <div class="hero-top">
          <div class="place">
            <div class="name">${esc(name)}</div>
            <div class="cond">${esc(COND_IT[cond] || cond)}</div>
          </div>
          <div class="big-icon">${iconSvg(cond, night, anim)}</div>
        </div>
        <div class="hero-temp">
          <div class="temp clickable" data-entity="${esc(this._config.entity)}">${fmt(a.temperature, 0)}<span>${esc(tu)}</span></div>
          <div class="temp-side">
            ${a.apparent_temperature != null ? `<div>Percepita ${fmt(a.apparent_temperature, 0)}°</div>` : ""}
            ${today ? `<div class="minmax"><span>↑ ${fmt(today.temperature, 0)}°</span><span>↓ ${fmt(today.templow, 0)}°</span></div>` : ""}
          </div>
        </div>
        <div class="chips">
          ${this._chip("mdi:water-percent", `${fmt(a.humidity, 0)}%`, "Umidità")}
          ${this._chip("mdi:navigation", `${fmt(a.wind_speed, 0)} ${esc(ws)} ${cardinal(a.wind_bearing)}`, "Vento", a.wind_bearing != null ? a.wind_bearing + 180 : null)}
          ${a.wind_gust_speed != null ? this._chip("mdi:weather-windy", `${fmt(a.wind_gust_speed, 0)} ${esc(ws)}`, "Raffica") : ""}
          ${this._chip("mdi:gauge", `${fmt(a.pressure, 0)} hPa`, "Pressione")}
          ${a.cloud_coverage != null ? this._chip("mdi:cloud-percent-outline", `${fmt(a.cloud_coverage, 0)}%`, "Nuvolosità") : ""}
          ${today && today.precipitation_probability != null ? this._chip("mdi:umbrella-outline", `${fmt(today.precipitation_probability, 0)}%`, "Prob. pioggia oggi") : ""}
        </div>
      </div>`;

    /* ---------- allerta meteo ARPA */
    let alertHtml = "";
    const al = sv("alert");
    if (this._has("alert") && al && al.state !== "unavailable" && al.state !== "unknown") {
      const at = al.attributes;
      const today = sv("alert_today")?.state;
      const tomorrow = sv("alert_tomorrow")?.state;
      const danger = sv("danger_now")?.state;
      const zoneTxt = `Zona ${esc(at.zona || "")}${at.nome_zona ? ` · ${esc(at.nome_zona)}` : ""}`;
      const pill = (lv, label) =>
        `<div class="apill" style="--ac:${ALERT_COLORS[lv] || "#9e9e9e"}"><span class="adot"></span><div><div class="apl">${label}</div><div class="apv">${esc(ALERT_TEXT[lv] || lv || "–")}</div></div></div>`;
      const issues = [];
      for (const ph of Object.keys(PHEN_IT)) {
        for (const [day, dl] of [["oggi", "oggi"], ["domani", "domani"]]) {
          const lv = at[`${ph}_${day}`];
          if (lv && lv !== "verde" && lv !== "non_valutato") issues.push(`<span class="aiss" style="--ac:${ALERT_COLORS[lv]}">${PHEN_IT[ph]} ${dl}: ${esc(ALERT_TEXT[lv])}</span>`);
        }
      }
      const allGreen = al.state === "verde" && (!danger || danger === "verde" || danger === "non_valutato");
      alertHtml = `
        <div class="section alert-sec ${allGreen ? "ok" : "warn"}" style="--ac:${ALERT_COLORS[al.state] || "#9e9e9e"}">
          <div class="sec-title">
            <span><ha-icon icon="${allGreen ? "mdi:shield-check-outline" : "mdi:alert"}"></ha-icon> ${allGreen ? "Nessuna allerta" : `Allerta ${esc((ALERT_TEXT[al.state] || al.state).toLowerCase())}`}</span>
            <span class="muted">${zoneTxt}</span>
          </div>
          <div class="apills clickable" data-entity="${esc(rel.alert)}">${pill(today, "Oggi")}${pill(tomorrow, "Domani")}
            ${danger && danger !== "non_valutato" ? pill(danger, "Pericolo in corso") : ""}</div>
          ${issues.length ? `<div class="aissues">${issues.join("")}</div>` : ""}
          ${at.effetti ? `<div class="aeff">${esc(at.effetti)}</div>` : ""}
          <div class="note">Bollettino ARPA ${esc(at.bollettino || "")}${at.link ? ` · <a href="${esc(at.link)}" target="_blank" rel="noopener">dettagli</a>` : ""}</div>
        </div>`;
    }

    /* ---------- pioggia in arrivo */
    let nowcastHtml = "";
    const mtr = sv("minutes_to_rain");
    const rnh = sv("rain_next_hour");
    if (this._has("nowcast") && rnh && rnh.state !== "unavailable") {
      const series = rnh.attributes.serie_15_minuti || [];
      const mins = mtr && !isNaN(parseFloat(mtr.state)) ? Number(mtr.state) : null;
      const snow = !!mtr?.attributes?.neve;
      const what = snow ? "Neve" : "Pioggia";
      let headline;
      if (mins === null) headline = "Niente pioggia nelle prossime 2 ore";
      else if (mins === 0) headline = snow ? "Sta nevicando" : "Sta piovendo";
      else headline = `${what} tra ${mins} min`;
      const maxMm = Math.max(1, ...series.map((x) => x.mm || 0));
      const bars = series
        .map((x) => {
          const d = new Date(x.t);
          const h = Math.round(((x.mm || 0) / maxMm) * 100);
          return `<div class="nbar" title="${fmt(x.mm, 1)} mm"><div class="nfill" style="height:${x.mm > 0 ? Math.max(h, 6) : 0}%"></div>
            <div class="nlab">${d.getHours().toString().padStart(2, "0")}:${d.getMinutes().toString().padStart(2, "0")}</div></div>`;
        })
        .join("");
      nowcastHtml = `
        <div class="section now-sec ${mins === null ? "dry" : "wet"}">
          <div class="sec-title">
            <span><ha-icon icon="${mins === null ? "mdi:weather-partly-cloudy" : snow ? "mdi:weather-snowy" : "mdi:weather-pouring"}"></ha-icon> ${headline}</span>
            <span class="muted">${rnh.state !== "unknown" ? `${fmt(rnh.state, 1)} mm nella prossima ora` : ""}</span>
          </div>
          ${series.length && mins !== null ? `<div class="nbars clickable" data-entity="${esc(rel.rain_next_hour)}">${bars}</div>` : ""}
        </div>`;
    }

    /* ---------- previsione testuale per domani */
    let tomorrowHtml = "";
    const ft = sv("forecast_text_tomorrow");
    if (this._has("tomorrow") && ft && ft.attributes.testo) {
      const fa = ft.attributes;
      const dTom = daily.find((d) => {
        const x = new Date(d.datetime);
        const t = new Date(Date.now() + 86400000);
        return sameDay(x, t);
      });
      const when = fa.giorno ? new Date(`${fa.giorno}T12:00:00`) : null;
      const dayName = when ? when.toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" }) : "";
      tomorrowHtml = `
        <div class="section tom-sec">
          <div class="sec-title">
            <span><ha-icon icon="mdi:text-box-outline"></ha-icon> Previsione per domani</span>
            <span class="muted">${esc(dayName)}</span>
          </div>
          <div class="tom clickable" data-entity="${esc(rel.forecast_text_tomorrow)}">
            ${dTom ? `<div class="tom-ic">${iconSvg(dTom.condition, false, false)}</div>` : ""}
            <div class="tom-body">
              <div class="tom-temp"><span class="tlo">${fmt(fa.minima, 0)}°</span><span class="tsep">/</span><span class="thi">${fmt(fa.massima, 0)}°</span>
                ${fa.pioggia_mm > 0 ? `<span class="train"><ha-icon icon="mdi:water"></ha-icon>${fmt(fa.pioggia_mm, 1)} mm</span>` : ""}</div>
              <div class="tom-text">${esc(fa.testo)}</div>
            </div>
          </div>
        </div>`;
    }

    /* ---------- qualità dell'aria */
    let airHtml = "";
    const aqi = sv("aqi");
    if (this._has("air") && aqi && !isNaN(parseFloat(aqi.state))) {
      const val = Number(aqi.state);
      const [catTxt, catCol] = AQI_CAT[aqi.attributes.categoria] || ["–", "#9e9e9e"];
      const pos = Math.min(val, 120) / 120 * 100;
      const ptile = (key, label) => {
        const st = sv(key);
        if (!st || isNaN(parseFloat(st.state))) return "";
        return `<div class="tile clickable" data-entity="${esc(rel[key])}"><div class="tv">${fmt(st.state, 0)}<small>µg/m³</small></div><div class="tl">${label}</div></div>`;
      };
      const maxT = aqi.attributes.massimo_domani;
      airHtml = `
        <div class="section air-sec">
          <div class="sec-title">
            <span><ha-icon icon="mdi:air-filter"></ha-icon> Qualità dell'aria: <b style="color:${AQI_TEXT[aqi.attributes.categoria] || catCol}">${catTxt}</b></span>
            <span class="muted">indice europeo ${fmt(val, 0)}</span>
          </div>
          <div class="aqbar clickable" data-entity="${esc(rel.aqi)}">
            <div class="aqscale" style="background:linear-gradient(90deg, ${AQI_SCALE.join(",")})"></div>
            <div class="aqmark" style="left:${pos.toFixed(1)}%"></div>
            <div class="aqlabels"><span>buona</span><span>moderata</span><span>pessima</span></div>
          </div>
          <div class="tiles">${ptile("pm10", "PM10")}${ptile("pm25", "PM2.5")}${ptile("ozone", "Ozono")}${ptile("no2", "NO₂")}</div>
          ${this._pollenHtml(sv, rel)}
          ${maxT != null ? `<div class="note">Domani: indice fino a ${fmt(maxT, 0)} (${(AQI_CAT[maxT <= 20 ? "buona" : maxT <= 40 ? "discreta" : maxT <= 60 ? "moderata" : maxT <= 80 ? "scadente" : maxT <= 100 ? "molto_scadente" : "pessima"] || ["–"])[0].toLowerCase()}) · dati CAMS Copernicus</div>` : ""}
        </div>`;
    }

    /* ---------- stazione ARPA */
    let station = "";
    if (this._has("station")) {
      const tiles = [];
      const tile = (key, icon, label, dec, extra = "") => {
        const s = sv(key);
        if (!s || s.state === "unavailable" || s.state === "unknown") return;
        const unit = s.attributes.unit_of_measurement || "";
        tiles.push(`
          <div class="tile clickable" data-entity="${esc(rel[key])}">
            <ha-icon icon="${icon}"></ha-icon>
            <div class="tv">${fmt(s.state, dec)}<small>${esc(unit)}</small>${extra}</div>
            <div class="tl">${label}</div>
          </div>`);
      };
      tile("temperature", "mdi:thermometer", "Temperatura", 1);
      tile("humidity", "mdi:water-percent", "Umidità", 0);
      tile("rain_1h", "mdi:weather-rainy", "Pioggia 1 h", 1);
      tile("rain_24h", "mdi:cup-water", "Pioggia 24 h", 1);
      tile("hydrometric_level", "mdi:waves-arrow-up", "Livello idrom.", 2);
      tile("snow_height", "mdi:snowflake", "Neve", 0);
      const wdir = sv("wind_direction");
      tile("wind_speed", "mdi:weather-windy", "Vento", 0, wdir && !isNaN(wdir.state) ? ` <span class="dir">${cardinal(Number(wdir.state))}</span>` : "");
      tile("wind_gust", "mdi:weather-windy-variant", "Raffica", 0);

      if (tiles.length) {
        const ref = sv("temperature") || sv("rain_24h") || sv("humidity");
        const stName = ref?.attributes?.stazione || a.stazione_arpa || "";
        const when = ref?.attributes?.ora_misura;
        const windSt = sv("wind_speed")?.attributes?.stazione;
        const ageH = when ? (Date.now() - new Date(when).getTime()) / 3600000 : null;
        station = `
          <div class="section">
            <div class="sec-title">
              <span><ha-icon icon="mdi:access-point"></ha-icon> Stazione ARPA ${esc(stName)}</span>
              <span class="muted">${when ? `misura delle ${timeHM(when)}${ageH != null && ageH >= 2 ? ` · ${Math.round(ageH)} h fa` : ""}` : ""}</span>
            </div>
            <div class="tiles">${tiles.join("")}</div>
            ${windSt && windSt !== stName ? `<div class="note">Vento: stazione ${esc(windSt)}</div>` : ""}
          </div>`;
      }
    }

    /* ---------- orarie */
    let hourly = "";
    const hf = (this._forecast.hourly || []).slice(0, Number(this._config.hours) || 24);
    if (this._has("hourly") && hf.length) {
      const chart = this._config.hourly_chart !== false && hf.length > 1;
      const body = chart ? this._hourChart(hf, true) : `<div class="hours">${this._hourCols(hf, false)}</div>`;
      hourly = `
        <div class="section">
          <div class="sec-title"><span><ha-icon icon="mdi:clock-outline"></ha-icon> Prossime ore</span></div>
          ${body}
        </div>`;
    }

    /* ---------- giornaliere */
    let dailyHtml = "";
    if (this._has("daily") && daily.length) {
      const lows = daily.map((d) => d.templow).filter((v) => v != null);
      const highs = daily.map((d) => d.temperature).filter((v) => v != null);
      const gmin = Math.min(...lows, ...highs);
      const gmax = Math.max(...lows, ...highs);
      const span = Math.max(gmax - gmin, 1);
      dailyHtml = `
        <div class="section">
          <div class="sec-title"><span><ha-icon icon="mdi:calendar-week"></ha-icon> Prossimi giorni</span></div>
          <div class="days">
            ${daily
              .map((d, di) => {
                const lo = d.templow ?? d.temperature;
                const hi = d.temperature;
                const left = ((lo - gmin) / span) * 100;
                const width = Math.max(((hi - lo) / span) * 100, 4);
                const rain = [];
                if (d.precipitation_probability) rain.push(`${fmt(d.precipitation_probability, 0)}%`);
                if (d.precipitation) rain.push(`${fmt(d.precipitation, 1)} mm`);
                const dkey = String(d.datetime).slice(0, 10);
                const open = this._openDay === dkey;
                return `<div class="day dsel${open ? " open" : ""}" data-day="${esc(dkey)}" data-idx="${di}" role="button" tabindex="0" aria-expanded="${open}">
                  <div class="dn">${dayLabel(d.datetime)}</div>
                  <div class="di">${iconSvg(d.condition, false, false)}</div>
                                    <div class="dlo">${fmt(lo, 0)}°</div>
                  <div class="bar"><span style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%"></span></div>
                  <div class="dhi">${fmt(hi, 0)}°</div>
                  ${rain.length ? `<div class="dr"><ha-icon icon="mdi:water"></ha-icon>${rain.join(" · ")}</div>` : ""}
                </div>${open ? this._dayDetail(d) : ""}`;
              })
              .join("")}
          </div>
        </div>`;
    }

    /* ---------- vento, UV e zero termico */
    let windHtml = "";
    if (this._has("wind")) {
      const sp = a.wind_speed != null ? Number(a.wind_speed) : null;
      const bear = a.wind_bearing != null ? Number(a.wind_bearing) : null;
      const gust = a.wind_gust_speed != null ? Number(a.wind_gust_speed) : null;
      const uvSt = sv("uv_index");
      const uv = a.uv_index != null ? Number(a.uv_index) : uvSt && !isNaN(parseFloat(uvSt.state)) ? Number(uvSt.state) : null;
      const uvMax = a.uv_max_oggi ?? uvSt?.attributes?.massimo_oggi ?? today?.uv_index;
      const fz = a.zero_termico ?? (sv("freezing_level") ? Number(sv("freezing_level").state) : null);
      const sl = a.quota_neve ?? (sv("snow_line") ? Number(sv("snow_line").state) : null);
      const comp = sp != null ? this._compass(bear, sp) : "";
      const lv = uvLevel(uv);
      const lvMax = uvLevel(uvMax);
      const uvPos = uv != null ? (Math.min(uv, 11) / 11) * 100 : null;
      const uvHtml = uv != null || uvMax != null ? `
            <div class="uvbox clickable" data-entity="${esc(rel.uv_index || this._config.entity)}">
              <div class="uvhead"><span class="uvval">${uv != null ? fmt(uv, 0) : "–"}</span>
                <span class="uvtxt"><b style="color:${lv ? lv[2] : "inherit"}">${lv ? lv[1] : "–"}</b><small>Indice UV adesso</small></span></div>
              <div class="uvbar"><div class="uvscale"></div>${uvPos != null ? `<div class="uvmark" style="left:${uvPos.toFixed(1)}%"></div>` : ""}</div>
              ${uvMax != null ? `<div class="note">Massimo oggi ${fmt(uvMax, 0)}${lvMax ? ` (${lvMax[1].toLowerCase()})` : ""}${lvMax && uvMax >= 6 ? " · proteggiti nelle ore centrali" : ""}</div>` : ""}
            </div>` : "";
      const tiles = [];
      if (fz != null && !isNaN(fz)) tiles.push(`<div class="tile clickable" data-entity="${esc(rel.freezing_level || this._config.entity)}"><ha-icon icon="mdi:snowflake-thermometer"></ha-icon><div class="tv">${fmtInt(fz)}<small>m</small></div><div class="tl">Zero termico</div></div>`);
      if (sl != null && !isNaN(sl)) tiles.push(`<div class="tile clickable" data-entity="${esc(rel.snow_line || this._config.entity)}"><ha-icon icon="mdi:image-filter-hdr"></ha-icon><div class="tv">${sl > 0 ? "~" + fmtInt(sl) : "suolo"}<small>${sl > 0 ? "m" : ""}</small></div><div class="tl">Quota neve (stima)</div></div>`);
      if (comp || uvHtml || tiles.length) {
        windHtml = `
          <div class="section wind-sec">
            <div class="sec-title"><span><ha-icon icon="mdi:weather-windy"></ha-icon> Vento, UV e zero termico</span></div>
            <div class="wgrid">
              ${comp ? `<div class="wbox clickable" data-entity="${esc(rel.wind_speed || this._config.entity)}">
                ${comp}
                <div class="wtxt"><div class="wsp">${fmt(sp, 0)}<small> ${esc(ws)}</small></div>
                  <div class="wdesc">${esc(beaufort(sp))}${bear != null ? ` da ${cardinal(bear)}` : ""}</div>
                  ${gust != null ? `<div class="muted">Raffiche ${fmt(gust, 0)} ${esc(ws)}</div>` : ""}</div>
              </div>` : ""}
              ${uvHtml}
            </div>
            ${tiles.length ? `<div class="tiles">${tiles.join("")}</div>` : ""}
          </div>`;
      }
    }

    const attribution = a.attribution ? `<div class="attr">${esc(a.attribution)}</div>` : "";

    // Struttura: uno slot per sezione, nell'ordine scelto. Le parti dinamiche si ridisegnano,
    // il radar resta (animazione continua) finché l'ordine non cambia.
    const order = resolveSections(this._config);
    const orderSig = order.join(",");
    if (!this._skeleton || !this.shadowRoot.contains(this._skeleton) || this._orderSig !== orderSig) {
      this.shadowRoot.innerHTML = `<style>${CSS}</style>${SVG_DEFS}
        <ha-card>${order.map((sec) => `<div class="slot s-${sec}"></div>`).join("")}<div class="p-attr"></div></ha-card>`;
      this._skeleton = this.shadowRoot.querySelector("ha-card");
      this._orderSig = orderSig;
      const onToggle = (e) => {
        const title = e.target.closest(".sec-title");
        if (!title || e.target.closest("a, button, input")) return;
        if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault();
        const slot = title.closest(".slot");
        const sec = slot && [...slot.classList].find((c) => c.startsWith("s-"))?.slice(2);
        if (sec) this._toggleSection(sec);
      };
      this._skeleton.addEventListener("click", onToggle);
      this._skeleton.addEventListener("keydown", onToggle);
      if (this._radar) {
        this._radar.destroy();
        this._radar = null;
      }
    }
    const card = this._skeleton;
    card.classList.toggle("noanim", !anim);
    const html = { current: header, alert: alertHtml, nowcast: nowcastHtml, tomorrow: tomorrowHtml, hourly, daily: dailyHtml, wind: windHtml, air: airHtml, station };
    for (const sec of order) {
      if (sec === "radar") continue;
      card.querySelector(`.s-${sec}`).innerHTML = html[sec] || "";
    }
    card.querySelector(".p-attr").innerHTML = attribution;
    this._updateRadar(a);
    this._applyCollapse();

    card.querySelectorAll(".clickable").forEach((el) =>
      el.addEventListener("click", () => this._moreInfo(el.dataset.entity))
    );
    card.querySelectorAll(".dsel").forEach((el) => {
      const toggle = (e) => {
        if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault();
        this._openDay = this._openDay === el.dataset.day ? null : el.dataset.day;
        this._render();
      };
      el.addEventListener("click", toggle);
      el.addEventListener("keydown", toggle);
    });
  }

  /* pollini: livello complessivo e tipi presenti */
  _pollenHtml(sv, rel) {
    const tot = sv("pollen");
    if (!tot || tot.state === "unavailable" || tot.state === "unknown") return "";
    const [txt, col] = POLLEN_LEVEL[tot.state] || ["–", "#9e9e9e"];
    const chips = Object.keys(POLLEN_NAMES)
      .map((k) => {
        const st = sv(`pollen_${k}`);
        const v = st ? parseFloat(st.state) : NaN;
        const lv = st?.attributes?.livello;
        if (isNaN(v) || !lv || lv === "assente") return "";
        const [lt, lc] = POLLEN_LEVEL[lv] || ["", "#9e9e9e"];
        return `<span class="pchip clickable" data-entity="${esc(rel[`pollen_${k}`])}" style="--pc:${lc}" title="${fmt(v, 0)} granuli/m³"><span class="pdot"></span>${POLLEN_NAMES[k]} <b>${lt.toLowerCase()}</b></span>`;
      })
      .join("");
    return `<div class="pollen">
        <div class="ptitle clickable" data-entity="${esc(rel.pollen)}"><ha-icon icon="mdi:flower-pollen"></ha-icon> Pollini: <b style="color:${col}">${txt}</b></div>
        ${chips ? `<div class="pchips">${chips}</div>` : ""}
      </div>`;
  }

  /* dettaglio di un giorno: grafico a passi di 3 ore + vento e UV */
  _dayDetail(d) {
    const key = String(d.datetime).slice(0, 10);
    const all = (this._forecast.hourly || []).filter((h) => sameDay(new Date(h.datetime), new Date(d.datetime)));
    const extra = [];
    if (d.wind_speed != null) extra.push(`Vento fino a ${fmt(d.wind_speed, 0)} km/h${d.wind_bearing != null ? ` da ${cardinal(d.wind_bearing)}` : ""}`);
    if (d.wind_gust_speed != null) extra.push(`raffiche ${fmt(d.wind_gust_speed, 0)} km/h`);
    const lv = uvLevel(d.uv_index);
    if (d.uv_index != null) extra.push(`UV max ${fmt(d.uv_index, 0)}${lv ? ` (${lv[1].toLowerCase()})` : ""}`);
    let chart;
    if (all.length >= 4) {
      // fasce di 3 ore: temperatura all'inizio, pioggia sommata, probabilità massima
      const slots = [];
      for (let i = 0; i < all.length; i += 3) {
        const grp = all.slice(i, i + 3);
        const mid = grp[Math.min(1, grp.length - 1)];
        const mm = grp.reduce((t, h) => t + (Number(h.precipitation) || 0), 0);
        const pps = grp.map((h) => h.precipitation_probability).filter((v) => v != null);
        slots.push({
          datetime: grp[0].datetime,
          condition: mid.condition,
          temperature: grp[0].temperature,
          precipitation: Math.round(mm * 10) / 10,
          precipitation_probability: pps.length ? Math.max(...pps) : null,
        });
      }
      // colonne adattate alla larghezza della card (niente scorrimento sul telefono)
      const avail = (this.clientWidth || 420) - 36;
      const cw = Math.max(40, Math.min(56, Math.floor((avail + 4) / slots.length)));
      chart = slots.length > 1 ? this._hourChart(slots, false, cw) : "";
    } else {
      chart = `<div class="note">Dettaglio orario non disponibile per questo giorno.</div>`;
    }
    return `<div class="dday" data-for="${esc(key)}">${chart}${extra.length ? `<div class="note ddx">${extra.join(" · ")}</div>` : ""}</div>`;
  }

  /* bussola del vento: la freccia indica dove va il vento, la lettera da dove arriva */
  _compass(bearing, speed) {
    const ticks = [];
    for (let i = 0; i < 36; i++) {
      const long = i % 9 === 0;
      const ang = (i * 10 * Math.PI) / 180;
      const r1 = long ? 33 : 35, r2 = 38;
      ticks.push(`<line x1="${(44 + r1 * Math.sin(ang)).toFixed(1)}" y1="${(44 - r1 * Math.cos(ang)).toFixed(1)}" x2="${(44 + r2 * Math.sin(ang)).toFixed(1)}" y2="${(44 - r2 * Math.cos(ang)).toFixed(1)}" class="${long ? "ctl" : "cts"}"/>`);
    }
    const lab = [["N", 44, 20], ["E", 69, 47.5], ["S", 44, 74], ["O", 19, 47.5]]
      .map(([t, x, y]) => `<text x="${x}" y="${y}" class="cl">${t}</text>`).join("");
    const calm = speed != null && speed < 1;
    const arrow = bearing == null || calm ? "" : `<g class="carrow" style="transform:rotate(${(bearing + 180) % 360}deg)">
        <path d="M44 14 L50.5 28 L44 25 L37.5 28 Z" class="chead"/><line x1="44" y1="26" x2="44" y2="68" class="cshaft"/>
        <circle cx="44" cy="70" r="3.2" class="ctail"/></g>`;
    return `<svg class="compass" viewBox="0 0 88 88" width="88" height="88"><circle cx="44" cy="44" r="40" class="cring"/>${ticks.join("")}${lab}${arrow}<circle cx="44" cy="44" r="2.5" class="chub"/></svg>`;
  }

  _updateRadar(attrs) {
    const slot = this._skeleton.querySelector(".s-radar");
    if (!slot || !this._has("radar")) {
      if (this._radar) {
        this._radar.destroy();
        this._radar = null;
      }
      if (slot) slot.innerHTML = "";
      return;
    }
    if (!this._radar) {
      this._radar = new RadarView(this);
      slot.innerHTML = "";
      slot.appendChild(this._radar.el);
    }
    const lat = Number(attrs.latitude ?? this._hass.config?.latitude);
    const lon = Number(attrs.longitude ?? this._hass.config?.longitude);
    if (isNaN(lat) || isNaN(lon)) return;
    this._radar.setHass(this._hass, this._config.radar_map);
    this._radar.configure({
      lat,
      lon,
      zoom: Number(this._config.radar_zoom) || 8,
      source: this._config.radar_source || "rainviewer",
      product: this._config.radar_product || "SRI",
      frames: Number(this._config.radar_frames) || 12,
      height: Number(this._config.radar_height) || 240,
      dark: !!this._hass.themes?.darkMode,
    });
  }

  /* colonne delle ore (ora, icona; senza grafico anche temperatura e pioggia) */
  _hourCols(hf, chart, cw = 56) {
    const st = cw !== 56 ? ` style="flex-basis:${cw - 4}px"` : "";
    return hf
      .map((h, i) => {
        const d = new Date(h.datetime);
        const p = h.precipitation;
        const pp = h.precipitation_probability;
        const rain = p != null && p > 0 ? `${fmt(p, 1)} mm` : pp ? `${fmt(pp, 0)}%` : "";
        const hh = d.getHours();
        const hhTxt = chart && hh === 0 && i > 0
          ? `<span class="hday">${esc(d.toLocaleDateString("it-IT", { weekday: "short" }).replace(".", ""))}</span>`
          : hh.toString().padStart(2, "0");
        return `<div class="hour"${st}>
          <div class="hh">${hhTxt}</div>
          <div class="hi">${iconSvg(h.condition, h.condition === "clear-night" || this._isNight(d), false)}</div>
          ${chart ? "" : `<div class="ht">${fmt(h.temperature, 0)}°</div>`}
          ${chart ? "" : `<div class="hp">${rain}</div>`}
        </div>`;
      })
      .join("");
  }

  /* grafico orario: linea della temperatura e barre della pioggia, allineati alle colonne */
  _hourChart(hf, highlightNow, cw = 56) {
    const CW = cw;
    const cols = this._hourCols(hf, true, CW);
    const W = hf.length * CW - 4;
    const temps = hf.map((h) => (h.temperature == null ? null : Number(h.temperature)));
    const tv = temps.filter((v) => v != null);
    const tmin = Math.min(...tv);
    const tmax = Math.max(...tv);
    const tspan = Math.max(tmax - tmin, 4);
    const tmid = (tmin + tmax) / 2;
    const T0 = 22, T1 = 74; // area temperatura (y)
    const anyRain = hf.some((h) => (h.precipitation != null && Number(h.precipitation) > 0) || h.precipitation_probability);
    const R0 = 86, R1 = anyRain ? 124 : 84; // area pioggia (y)
    const H = anyRain ? 128 : 88;
    const x = (i) => i * CW + (CW - 4) / 2;
    const yT = (t) => T1 - ((t - (tmid - tspan / 2)) / tspan) * (T1 - T0);
    const pts = temps.map((t, i) => (t == null ? null : [x(i), yT(t)])).filter(Boolean);
    // curva morbida (Catmull-Rom -> Bezier)
    let path = `M${pts[0][0]},${pts[0][1].toFixed(1)}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i - 1] || pts[i];
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p3 = pts[i + 2] || p2;
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      path += ` C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0]},${p2[1].toFixed(1)}`;
    }
    const last = pts[pts.length - 1];
    const area = `${path} L${last[0]},${T1 + 10} L${pts[0][0]},${T1 + 10} Z`;
    // colori per temperatura
    const tcol = (t) => {
      const st = [[-10, "#7a5cff"], [0, "#4fa3ff"], [10, "#3fc1a5"], [20, "#ffc23d"], [30, "#ff7a2f"], [40, "#e0303a"]];
      if (t <= st[0][0]) return st[0][1];
      for (let i = 1; i < st.length; i++) if (t <= st[i][0]) return t - st[i - 1][0] < st[i][0] - t ? st[i - 1][1] : st[i][1];
      return st[st.length - 1][1];
    };
    const gid = this._gid || (this._gid = "mp" + Math.random().toString(36).slice(2, 8));
    const stops = [];
    for (let k = 0; k <= 6; k++) {
      const t = tmid + tspan / 2 - (k / 6) * tspan;
      stops.push(`<stop offset="${((k / 6) * 100).toFixed(0)}%" stop-color="${tcol(t)}"/>`);
    }
    // ora attuale e mezzanotte
    let bg = "";
    hf.forEach((h, i) => {
      const d = new Date(h.datetime);
      if (d.getHours() === 0 && i > 0) bg += `<line x1="${i * CW - 2}" y1="0" x2="${i * CW - 2}" y2="${H}" class="hmid"/>`;
    });
    // pioggia
    const mm = hf.map((h) => (h.precipitation != null ? Number(h.precipitation) : 0));
    const pmax = Math.max(2, ...mm);
    let bars = "";
    let labels = "";
    hf.forEach((h, i) => {
      const pp = h.precipitation_probability;
      const v = mm[i];
      if (v > 0) {
        const bh = Math.max(3, Math.sqrt(v / pmax) * (R1 - R0));
        bars += `<rect x="${x(i) - 11}" y="${(R1 - bh).toFixed(1)}" width="22" height="${bh.toFixed(1)}" rx="3" class="hbar"/>`;
        labels += `<text x="${x(i)}" y="${(R1 - bh - 3).toFixed(1)}" class="hpl">${fmt(v, 1)}</text>`;
      } else if (pp) {
        const bh = Math.max(2, (pp / 100) * (R1 - R0) * 0.6);
        bars += `<rect x="${x(i) - 11}" y="${(R1 - bh).toFixed(1)}" width="22" height="${bh.toFixed(1)}" rx="3" class="hbar prob"/>`;
        if (pp >= 10) labels += `<text x="${x(i)}" y="${(R1 - bh - 3).toFixed(1)}" class="hpl prob">${fmt(pp, 0)}%</text>`;
      }
    });
    const dots = temps
      .map((t, i) => (t == null ? "" : `<circle cx="${x(i)}" cy="${yT(t).toFixed(1)}" r="${i === 0 ? 4 : 2.6}" fill="${tcol(t)}" class="hdot"/>
        <text x="${x(i)}" y="${(yT(t) - 8).toFixed(1)}" class="htl">${fmt(t, 0)}°</text>`))
      .join("");
    const svg = `<svg class="hchart" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
        <defs>
          <linearGradient id="${gid}l" gradientUnits="userSpaceOnUse" x1="0" y1="${T0}" x2="0" y2="${T1}">${stops.join("")}</linearGradient>
          <linearGradient id="${gid}a" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#ffb03a" stop-opacity=".28"/><stop offset="100%" stop-color="#4fa3ff" stop-opacity="0"/>
          </linearGradient>
        </defs>
        ${bg}
        ${anyRain ? `<line x1="0" y1="${R1 + 0.5}" x2="${W}" y2="${R1 + 0.5}" class="hbase"/>` : ""}
        ${bars}${labels}
        <path d="${area}" fill="url(#${gid}a)"/>
        <path d="${path}" fill="none" stroke="url(#${gid}l)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        ${dots}
      </svg>`;
    return `<div class="hours chart"><div class="hwrap" style="width:${W}px">${highlightNow ? '<div class="hnowcol"></div>' : ""}<div class="hrow">${cols}</div>${svg}</div></div>`;
  }

  _chip(icon, value, title, rotate = null) {
    const style = rotate != null ? ` style="transform:rotate(${rotate}deg)"` : "";
    return `<div class="chip" title="${esc(title)}"><ha-icon icon="${icon}"${style}></ha-icon><span>${value}</span></div>`;
  }
}

/* ------------------------------------------------------------------ CSS */

const CSS = `
:host { display:block; }
ha-card { overflow:hidden; }
.warn { padding:16px; color: var(--error-color); }
.clickable { cursor:pointer; }
.hero {
  position:relative; padding:18px 18px 14px; color:#fff;
  background: linear-gradient(160deg, var(--c1), var(--c2));
  text-shadow: 0 1px 3px rgba(0,0,0,.45);
}
.hero-top { display:flex; justify-content:space-between; align-items:flex-start; }
.name { font-size:1.15em; font-weight:600; letter-spacing:.2px; }
.cond { opacity:.9; margin-top:2px; }
.big-icon { width:96px; height:96px; margin:-10px -6px -18px 0; filter: drop-shadow(0 4px 8px rgba(0,0,0,.18)); }
.big-icon svg { width:100%; height:100%; }
.hero-temp { display:flex; align-items:flex-end; gap:14px; margin-top:4px; }
.temp { font-size:4em; font-weight:300; line-height:1; }
.temp span { font-size:.38em; vertical-align:top; margin-left:2px; opacity:.85; }
.temp-side { padding-bottom:8px; font-size:.95em; opacity:.95; display:flex; flex-direction:column; gap:3px; }
.minmax { display:flex; gap:10px; font-weight:500; }
.chips { display:flex; flex-wrap:wrap; gap:6px; margin-top:14px; }
.chip {
  display:flex; align-items:center; gap:5px; padding:4px 10px 4px 7px; border-radius:999px;
  /* pillole scure semitrasparenti: il testo bianco si legge anche con sfondi chiari (nebbia, neve) */
  background: rgba(0,0,0,.24); backdrop-filter: blur(4px); font-size:.85em; white-space:nowrap;
}
.chip ha-icon { --mdc-icon-size:16px; transition: transform .6s; }
.section { padding:12px 16px 4px; }
.section + .section { border-top:1px solid var(--divider-color); }
.sec-title {
  display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;
  font-weight:500; color: var(--primary-text-color); margin-bottom:10px;
}
.sec-title ha-icon { --mdc-icon-size:18px; color: var(--state-icon-color, var(--primary-color)); vertical-align:-3px; margin-right:2px; }
.muted, .note { color: var(--secondary-text-color); font-size:.85em; font-weight:400; }
.note { margin:-2px 0 8px; }
.tiles { display:grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap:8px; margin-bottom:8px; }
.tile {
  border-radius:12px; padding:10px; background: var(--secondary-background-color, rgba(127,127,127,.08));
  display:flex; flex-direction:column; gap:2px; transition: transform .15s;
}
.tile:hover { transform: translateY(-1px); }
.tile ha-icon { --mdc-icon-size:20px; color: var(--state-icon-color, var(--primary-color)); }
.tv { font-size:1.25em; font-weight:600; color: var(--primary-text-color); }
.tv small { font-size:.6em; font-weight:400; margin-left:2px; color: var(--secondary-text-color); }
.tv .dir { font-size:.6em; font-weight:500; color: var(--secondary-text-color); }
.tl { font-size:.78em; color: var(--secondary-text-color); }
.hours { display:flex; gap:4px; overflow-x:auto; padding-bottom:10px; scrollbar-width:thin; }
.hour { flex:0 0 52px; text-align:center; border-radius:12px; padding:6px 0; }
.hour:first-child { background: var(--secondary-background-color, rgba(127,127,127,.08)); }
.hh { font-size:.8em; color: var(--secondary-text-color); }
.hi { width:36px; height:36px; margin:2px auto; }
.hi svg, .di svg { width:100%; height:100%; }
.ht { font-weight:600; color: var(--primary-text-color); }
.hp { font-size:.72em; color:#3b8fe0; min-height:1.1em; }
.hours.chart { display:block; }
.hrow { display:flex; gap:4px; }
.hours.chart .hour { padding:4px 0 0; position:relative; }
.hours.chart .hour:first-child { background:none; }
.hwrap { position:relative; }
.hnowcol { position:absolute; left:0; top:0; bottom:0; width:52px; border-radius:12px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
.hwrap .hrow, .hwrap .hchart { position:relative; }
.hday { font-weight:600; text-transform:capitalize; color: var(--primary-color); }
.hchart { display:block; overflow:visible; font-family:inherit; }
.hchart .hmid { stroke: var(--divider-color, rgba(127,127,127,.3)); stroke-dasharray:3 3; }
.hchart .hbase { stroke: var(--divider-color, rgba(127,127,127,.25)); }
.hchart .hbar { fill:#3b8fe0; opacity:.85; }
.hchart .hbar.prob { opacity:.25; }
.hchart .hpl { font-size:10px; fill:#3b8fe0; text-anchor:middle; font-weight:500; }
.hchart .hpl.prob { opacity:.75; }
.hchart .htl { font-size:12.5px; font-weight:600; fill: var(--primary-text-color); text-anchor:middle; }
.hchart .hdot { stroke: var(--ha-card-background, var(--card-background-color, #fff)); stroke-width:1.5; }
.days { display:flex; flex-direction:column; margin-bottom:8px; }
.day {
  display:grid; grid-template-columns: 4.8em 34px 2.6em minmax(44px, 1fr) 2.6em; align-items:center; column-gap:6px; row-gap:0;
  padding:4px 0; color: var(--primary-text-color);
}
.dn { font-weight:500; }
.di { width:32px; height:32px; }
/* pioggia su una riga sotto il nome del giorno: si legge per intero su PC e telefono */
.dr { grid-column: 1 / -1; grid-row: 2; font-size:.78em; color:#3b8fe0; white-space:nowrap; margin-top:-2px; }
.dr ha-icon { --mdc-icon-size:13px; vertical-align:-2px; }
.dlo { text-align:right; color: var(--secondary-text-color); white-space:nowrap; }
.dhi { font-weight:600; white-space:nowrap; }
.bar { position:relative; height:6px; border-radius:3px; background: var(--divider-color, rgba(127,127,127,.2)); }
.bar span { position:absolute; top:0; bottom:0; border-radius:3px; background: linear-gradient(90deg, #4fa3ff, #ffc23d, #ff7a2f); }
.attr { padding:2px 16px 12px; font-size:.7em; color: var(--secondary-text-color); }

/* radar */
/* allerta */
.alert-sec.warn { background: color-mix(in srgb, var(--ac) 14%, transparent); }
.alert-sec .sec-title > span:first-child ha-icon { color: var(--ac); }
.apills { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
.apill { display:flex; align-items:center; gap:8px; padding:6px 12px 6px 8px; border-radius:12px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
.adot { width:14px; height:14px; border-radius:50%; background: var(--ac); box-shadow: 0 0 0 3px color-mix(in srgb, var(--ac) 30%, transparent); }
.apl { font-size:.72em; color: var(--secondary-text-color); }
.apv { font-weight:600; color: var(--primary-text-color); }
.aissues { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; }
.aiss { font-size:.8em; padding:3px 8px; border-radius:999px; border-left:4px solid var(--ac); background: var(--secondary-background-color, rgba(127,127,127,.08)); color: var(--primary-text-color); }
.aeff { font-size:.85em; color: var(--primary-text-color); margin-bottom:6px; }
.alert-sec .note a { color: var(--primary-color); }
.alert-sec .note { margin-bottom:10px; }
/* pioggia in arrivo */
.now-sec.wet .sec-title > span:first-child { color:#3b8fe0; }
.nbars { display:flex; align-items:flex-end; gap:4px; height:70px; margin-bottom:22px; }
.nbar { position:relative; flex:1; height:100%; display:flex; align-items:flex-end; border-radius:6px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
.nfill { width:100%; border-radius:6px; background: linear-gradient(180deg, #5db0ff, #1e6bd6); transition: height .4s; }
.nlab { position:absolute; bottom:-18px; left:0; right:0; text-align:center; font-size:.68em; color: var(--secondary-text-color); }
/* qualità aria */
.aqbar { position:relative; margin:2px 0 26px; }
.aqscale { height:8px; border-radius:4px; }
.aqmark { position:absolute; top:-4px; width:4px; height:16px; margin-left:-2px; border-radius:2px; background: var(--primary-text-color); box-shadow:0 0 0 2px var(--card-background-color, #fff); }
.aqlabels { position:absolute; top:12px; left:0; right:0; display:flex; justify-content:space-between; font-size:.68em; color: var(--secondary-text-color); }

/* previsione per domani */
.tom { display:flex; gap:12px; align-items:flex-start; margin-bottom:12px; }
.tom-ic { flex:0 0 56px; width:56px; height:56px; }
.tom-ic svg { width:100%; height:100%; }
.tom-temp { display:flex; align-items:baseline; gap:4px; margin-bottom:4px; color: var(--primary-text-color); }
.tom-temp .tlo { color: var(--secondary-text-color); font-size:1.05em; }
.tom-temp .tsep { color: var(--secondary-text-color); }
.tom-temp .thi { font-weight:600; font-size:1.25em; }
.tom-temp .train { margin-left:10px; font-size:.85em; color:#3b8fe0; }
.tom-temp .train ha-icon { --mdc-icon-size:14px; vertical-align:-2px; }
.tom-text { line-height:1.45; color: var(--primary-text-color); font-size:.95em; }

/* tendine */
.slot .sec-title[role=button] { cursor:pointer; user-select:none; border-radius:8px; }
.slot .sec-title[role=button]:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
.sec-title .chev { --mdc-icon-size:22px; margin-left:auto; color: var(--secondary-text-color); transition: transform .25s; }
.sec-title > span + .chev { margin-left:4px; }
.slot.collapsed .chev { transform: rotate(180deg); }
/* freccia sulla riga del titolo, testo secondario sotto (tranne il radar, che ha l'orario a destra) */
.slot:not(.s-radar) .sec-title > span:first-child { order:1; }
.slot:not(.s-radar) .sec-title .chev { order:2; }
.slot:not(.s-radar) .sec-title .muted { order:3; flex-basis:100%; margin-top:-6px; }
.slot.collapsed .section { padding-bottom:2px; }
.slot.collapsed .section > :not(.sec-title) { display:none; }
.slot:not(.collapsed) .section > :not(.sec-title) { animation: mp-open .25s ease-out; }
@keyframes mp-open { from { opacity:0; transform: translateY(-6px); } to { opacity:1; transform:none; } }
@media (prefers-reduced-motion: reduce) { .slot .section > * { animation:none !important; } .sec-title .chev { transition:none; } }

/* separatore tra sezioni, qualunque sia l'ordine */
.slot:empty { display:none; }
.slot ~ .slot > .section:first-child { border-top:1px solid var(--divider-color); }
.slot:first-child > .section:first-child { border-top:none; }
.rmap {
  position:relative; overflow:hidden; border-radius:12px; background:#1f2328;
  isolation:isolate; touch-action:pan-y;
}
.rbase img, .rframe canvas, .rframe img, .rlabels-map img { position:absolute; width:257px; height:257px; max-width:none; user-select:none; pointer-events:none; }
.rlabels-map { position:absolute; inset:0; z-index:1; pointer-events:none; }
/* mappa OSM di HA resa scura come la mappa integrata di HA */
.rbase.terrain img { filter: brightness(.6) saturate(.55) contrast(1.05); }
.rbase.ha img { filter: invert(1) hue-rotate(180deg) brightness(.95) contrast(.9) saturate(.6); }
.rframe { position:absolute; inset:0; opacity:0; transition: opacity .25s; }
.rframe.on { opacity:1; }
.rframe canvas { image-rendering:auto; }
.rpin { position:absolute; left:50%; top:50%; width:0; height:0; z-index:2; }
.rpin span {
  position:absolute; left:-6px; top:-6px; width:12px; height:12px; border-radius:50%;
  background:#ff3b30; border:2px solid #fff; box-shadow:0 0 0 0 rgba(255,59,48,.6); animation: mp-pulse 2s infinite;
}
.rlink {
  position:absolute; right:8px; top:8px; z-index:3; width:30px; height:30px; border-radius:8px;
  display:flex; align-items:center; justify-content:center; background: rgba(0,0,0,.45); color:#fff;
}
.rlink ha-icon { --mdc-icon-size:16px; }
.rmsg { position:absolute; left:0; right:0; bottom:8px; text-align:center; font-size:.8em; color:#fff; text-shadow:0 1px 2px #000; }
.rbar { display:flex; align-items:center; gap:8px; margin:8px 0 2px; }
.rplay {
  flex:0 0 auto; width:32px; height:32px; border-radius:50%; border:none; cursor:pointer;
  background: var(--primary-color); color: var(--text-primary-color, #fff); display:flex; align-items:center; justify-content:center;
}
.rplay ha-icon { --mdc-icon-size:18px; }
.rslider { flex:1 1 auto; min-width:60px; accent-color: var(--primary-color); }
.rlegend { font-size:.7em; color: var(--secondary-text-color); margin:2px 0 4px; }
.rgrad { height:6px; border-radius:3px; }
.rlabels { display:flex; justify-content:space-between; margin-top:2px; }
.rsrc { font-size:.7em; margin:2px 0 10px; }
@keyframes mp-pulse { 0% { box-shadow:0 0 0 0 rgba(255,59,48,.6); } 70% { box-shadow:0 0 0 10px rgba(255,59,48,0); } 100% { box-shadow:0 0 0 0 rgba(255,59,48,0); } }

/* animazioni */
.wx .spin { animation: mp-spin 18s linear infinite; }
.wx .drift { animation: mp-drift 6s ease-in-out infinite; }
.wx .drift.slow { animation-duration: 9s; }
.wx .drop { animation: mp-drop 1.1s linear infinite; }
.wx .flake { animation: mp-flake 2.4s linear infinite; }
.wx .bolt { animation: mp-bolt 3s steps(1) infinite; }
.wx .twinkle { animation: mp-twinkle 3s ease-in-out infinite; }
.wx .fogl { animation: mp-drift 5s ease-in-out infinite; }
.wx.still *, .noanim .wx * { animation: none !important; }
@keyframes mp-spin { to { transform: rotate(360deg); } }
@keyframes mp-drift { 0%,100% { transform: translateX(0); } 50% { transform: translateX(4px); } }
@keyframes mp-drop { 0% { transform: translateY(-6px); opacity:0; } 30% { opacity:1; } 100% { transform: translateY(8px); opacity:0; } }
@keyframes mp-flake { 0% { transform: translateY(-8px); opacity:0; } 30% { opacity:1; } 100% { transform: translateY(6px); opacity:0; } }
@keyframes mp-bolt { 0%,100% { opacity:1; } 45% { opacity:.2; } 50% { opacity:1; } 55% { opacity:.3; } }
@keyframes mp-twinkle { 0%,100% { opacity:1; } 50% { opacity:.35; } }
.wx .drift { transform-box: fill-box; }
@media (prefers-reduced-motion: reduce) { .wx * { animation:none !important; } }
@media (max-width: 420px) {
  .day { grid-template-columns: 4.6em 30px 2.5em minmax(40px, 1fr) 2.5em; }
}

/* sfondo animato */
.hero { overflow:hidden; }
.hero > :not(.fx) { position:relative; z-index:1; }
.fx { position:absolute; inset:0; pointer-events:none; overflow:hidden; container-type:inline-size; }
.fx i { position:absolute; display:block; }
.fx .drop { top:-30px; width:1.5px; border-radius:1px; background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(255,255,255,.55));
  animation: mp-rain linear infinite; transform: rotate(12deg); }
.fx .flake { top:-10px; border-radius:50%; background: rgba(255,255,255,.85); animation: mp-snow linear infinite; }
.fx .fogband { left:-40%; width:180%; height:38%; border-radius:50%;
  background: radial-gradient(ellipse at center, rgba(255,255,255,.24), rgba(255,255,255,0) 70%); animation: mp-fog ease-in-out infinite alternate; }
.fx .fb0 { top:8%; animation-duration:14s; }
.fx .fb1 { top:38%; animation-duration:19s; animation-delay:-6s; }
.fx .fb2 { top:66%; animation-duration:16s; animation-delay:-11s; }
.fx .flash { inset:0; background: rgba(255,255,255,.9); opacity:0; animation: mp-flash 7s infinite; }
.fx .cl { left:0; border-radius:50%; opacity:.75; filter: blur(6px); animation: mp-cloud linear infinite;
  background:
    radial-gradient(ellipse 30% 45% at 30% 60%, rgba(255,255,255,.55), transparent 70%),
    radial-gradient(ellipse 34% 55% at 52% 42%, rgba(255,255,255,.6), transparent 70%),
    radial-gradient(ellipse 30% 42% at 74% 62%, rgba(255,255,255,.5), transparent 70%); }
.fx .cl.dk { opacity:.45; filter: blur(7px) brightness(.55); }
.fx .glow { right:-60px; top:-70px; width:240px; height:240px; border-radius:50%;
  background: radial-gradient(circle, rgba(255,236,170,.55), rgba(255,210,90,.18) 45%, transparent 70%); animation: mp-glow 6s ease-in-out infinite; }
@keyframes mp-cloud { from { transform: translateX(-110%); } to { transform: translateX(calc(100cqw + 20%)); } }
@keyframes mp-glow { 0%,100% { transform: scale(1); opacity:.85; } 50% { transform: scale(1.12); opacity:1; } }
.fx .star { width:2px; height:2px; border-radius:50%; background:#fff; animation: mp-twinkle 3.5s ease-in-out infinite; }
.fx .gust { left:-30%; width:30%; height:1.5px; border-radius:2px; background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.5), rgba(255,255,255,0)); animation: mp-gust 3s linear infinite; }
@keyframes mp-rain { from { transform: translate(0, 0) rotate(12deg); } to { transform: translate(-60px, 300px) rotate(12deg); } }
@keyframes mp-snow { 0% { transform: translate(0, 0); } 50% { transform: translate(14px, 150px); } 100% { transform: translate(-6px, 300px); } }
@keyframes mp-fog { from { transform: translateX(-8%); } to { transform: translateX(14%); } }
@keyframes mp-flash { 0%, 91%, 95%, 100% { opacity:0; } 92% { opacity:.55; } 93% { opacity:.1; } 94% { opacity:.4; } }
@keyframes mp-gust { from { transform: translateX(0); } to { transform: translateX(480%); } }
.noanim .fx { display:none; }
@media (prefers-reduced-motion: reduce) { .fx { display:none; } }

/* dettaglio giorno */
.dsel { cursor:pointer; border-radius:10px; margin:0 -6px; padding:4px 6px; transition: background .15s; }
.dsel.open { background: var(--secondary-background-color, rgba(127,127,127,.08)); }
@media (hover: hover) { .dsel:hover { background: var(--secondary-background-color, rgba(127,127,127,.08)); } }
.dsel { -webkit-tap-highlight-color: transparent; }
.dsel:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
.dday { margin:2px 0 8px; padding:8px 0 0; animation: mp-open .25s ease-out; }
.dday .hours.chart { padding-bottom:4px; }
.ddx { margin:4px 0 2px; }

/* vento, UV, zero termico */
.wgrid { display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:8px; margin-bottom:8px; }
.wbox, .uvbox { border-radius:12px; padding:10px 12px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
.wbox { display:flex; align-items:center; gap:12px; }
.compass { flex:0 0 auto; }
.compass .cring { fill:none; stroke: var(--divider-color, rgba(127,127,127,.3)); stroke-width:1.5; }
.compass .ctl { stroke: var(--secondary-text-color); stroke-width:1.6; }
.compass .cts { stroke: var(--divider-color, rgba(127,127,127,.35)); stroke-width:1; }
.compass .cl { font-size:9.5px; font-weight:600; fill: var(--secondary-text-color); text-anchor:middle; }
.compass .carrow { transform-origin:44px 44px; transition: transform 1s cubic-bezier(.3,1.4,.5,1); }
.compass .chead { fill: var(--primary-color, #03a9f4); }
.compass .cshaft { stroke: var(--primary-color, #03a9f4); stroke-width:2.6; stroke-linecap:round; }
.compass .ctail { fill:none; stroke: var(--primary-color, #03a9f4); stroke-width:2; }
.compass .chub { fill: var(--primary-text-color); }
.wsp { font-size:1.6em; font-weight:600; color: var(--primary-text-color); line-height:1.1; }
.wsp small { font-size:.5em; font-weight:400; color: var(--secondary-text-color); }
.wdesc { font-weight:500; color: var(--primary-text-color); margin:2px 0; }
.uvhead { display:flex; align-items:center; gap:10px; }
.uvval { font-size:2em; font-weight:600; color: var(--primary-text-color); line-height:1; min-width:1ch; }
.uvtxt { display:flex; flex-direction:column; }
.uvtxt small { color: var(--secondary-text-color); font-size:.78em; }
.uvbar { position:relative; margin:10px 0 8px; }
.uvscale { height:6px; border-radius:3px; background: linear-gradient(90deg, #3ea72d 0%, #3ea72d 22%, #e8b400 30%, #e8b400 48%, #f18b00 56%, #f18b00 66%, #e53210 74%, #e53210 90%, #b567a4 100%); }
.uvmark { position:absolute; top:-4px; width:4px; height:14px; margin-left:-2px; border-radius:2px; background: var(--primary-text-color); box-shadow:0 0 0 2px var(--ha-card-background, var(--card-background-color, #fff)); }
.uvbox .note { margin:0; }

/* pollini */
.pollen { margin:2px 0 10px; }
.ptitle { font-weight:500; color: var(--primary-text-color); margin-bottom:6px; }
.ptitle ha-icon { --mdc-icon-size:18px; color: var(--state-icon-color, var(--primary-color)); vertical-align:-3px; }
.pchips { display:flex; flex-wrap:wrap; gap:6px; }
.pchip { display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px; font-size:.85em;
  background: var(--secondary-background-color, rgba(127,127,127,.08)); color: var(--primary-text-color); }
.pchip b { font-weight:600; color: var(--pc); }
.pdot { width:8px; height:8px; border-radius:50%; background: var(--pc); }
`;

/* ------------------------------------------------------------------ editor */

class MeteoPiemonteCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    else this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) =>
        ({
          entity: "Entità meteo",
          name: "Nome (opzionale)",
          sections: "Sezioni e ordine (trascina per riordinare, togli per nascondere)",
          collapsed: "Sezioni chiuse a tendina all'apertura",
          hours: "Ore da mostrare",
          hourly_chart: "Grafico prossime ore",
          animated: "Animazioni (icone e sfondo)",
          radar_source: "Fonte radar",
          radar_product: "Prodotto radar (solo Protezione Civile)",
          radar_zoom: "Zoom radar",
          radar_frames: "Fotogrammi animazione (RainViewer 10 min, Protezione Civile 5 min)",
          radar_height: "Altezza mappa radar (px)",
          radar_map: "Mappa di base",
        })[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this._config = ev.detail.value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { domain: "weather" } } },
      { name: "name", selector: { text: {} } },
      {
        name: "sections",
        selector: {
          select: {
            multiple: true,
            reorder: true,
            mode: "list",
            options: SECTIONS.map((v) => ({ value: v, label: SECTION_LABELS[v] })),
          },
        },
      },
      {
        name: "collapsed",
        selector: {
          select: {
            multiple: true,
            mode: "list",
            options: COLLAPSIBLE.map((v) => ({ value: v, label: SECTION_LABELS[v] })),
          },
        },
      },
      {
        type: "grid",
        name: "",
        schema: [
          { name: "hours", selector: { number: { min: 6, max: 72, step: 1, mode: "box" } } },
          { name: "animated", selector: { boolean: {} } },
          { name: "hourly_chart", selector: { boolean: {} } },
        ],
      },
      {
        name: "radar_source",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "rainviewer", label: "RainViewer (ultime 2 ore, aggiornato ogni 10 min)" },
              { value: "dpc", label: "Protezione Civile – Radar-DPC (più recente, ogni 5 min)" },
            ],
          },
        },
      },
      {
        type: "grid",
        name: "",
        schema: [
          {
            name: "radar_product",
            selector: {
              select: {
                mode: "dropdown",
                options: [
                  { value: "SRI", label: "Intensità pioggia al suolo (SRI)" },
                  { value: "VMI", label: "Riflettività massima (VMI)" },
                ],
              },
            },
          },
          { name: "radar_zoom", selector: { number: { min: 7, max: 10, step: 1, mode: "slider" } } },
          { name: "radar_frames", selector: { number: { min: 1, max: 36, step: 1, mode: "box" } } },
          { name: "radar_height", selector: { number: { min: 150, max: 500, step: 10, mode: "box" } } },
        ],
      },
      {
        name: "radar_map",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "auto", label: "Mappa di Home Assistant (OSM, nomi in italiano) – se non disponibile Esri" },
              { value: "terrain", label: "Terreno (satellite Esri, scurito)" },
              { value: "esri", label: "Esri grigio scuro" },
            ],
          },
        },
      },
    ];
    // le vecchie opzioni show_xxx vengono convertite nell'elenco sezioni
    const cfg = { ...this._config };
    if (!Array.isArray(cfg.sections)) cfg.sections = resolveSections(cfg);
    for (const f of Object.values(LEGACY_FLAGS)) delete cfg[f];
    this._form.data = {
      hours: 24,
      hourly_chart: true,
      animated: true,
      radar_source: "rainviewer",
      radar_product: "SRI",
      radar_zoom: 8,
      radar_frames: 12,
      radar_height: 240,
      radar_map: "auto",
      ...cfg,
    };
  }
}

if (!customElements.get("meteo-piemonte-card")) customElements.define("meteo-piemonte-card", MeteoPiemonteCard);
if (!customElements.get("meteo-piemonte-card-editor")) customElements.define("meteo-piemonte-card-editor", MeteoPiemonteCardEditor);

window.customCards = window.customCards || [];
if (!window.customCards.find((c) => c.type === "meteo-piemonte-card")) {
  window.customCards.push({
    type: "meteo-piemonte-card",
    name: "Meteo Piemonte",
    description: "Meteo attuale, misure stazione ARPA, previsioni orarie e a 7 giorni (ICON-2I).",
    preview: true,
    documentationURL: "https://github.com/ichnusa82/meteo_piemonte",
  });
}

console.info(`%c METEO-PIEMONTE-CARD %c v${CARD_VERSION} `, "color:#fff;background:#1f6fd1;font-weight:700", "color:#1f6fd1;background:#eaf3fd");
