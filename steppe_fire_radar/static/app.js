"use strict";

const TZ = "Asia/Almaty"; // Kazakhstan uses one time zone, UTC+5, since March 2024
const LOCALES = { kk: "kk-KZ", ru: "ru-RU", en: "en-GB" };

const T = {
  ru: {
    fire: "огонь", title: "Радар степных пожаров",
    checkMe: "Проверить моё место", tgAlerts: "Оповещения в Telegram", locating: "Определяю место…",
    noGeo: "Браузер не дал геопозицию. Разрешите доступ к местоположению или напишите село боту в Telegram.",
    mineSafe: "В 50 км от вас пожаров нет.",
    mineEta: (at, d) => `Огонь может дойти до вас к ${at}. Пожар в ${d} км.`,
    mineNear: (d) => `Пожар в ${d} км от вас. Прогноз на 3 часа сюда не доходит.`,
    mineFar: (d) => `Ближайший пожар в ${d} км, прогноз сюда не доходит.`, live: "Сейчас", demo: "Демо", atRisk: "Сёла под угрозой", fires: "Пожары",
    disclaimer: "Оценка по спутникам и модели, не замена МЧС. Видите огонь — звоните 112.", sources: "Данные:",
    updated: (t) => `Обновлено в ${t}`, loading: "Загружаю спутниковые данные…",
    warming: "Первая загрузка со спутников ещё идёт. Обновлю страницу сама через минуту.",
    failed: "Сервер не ответил. Проверьте соединение, страница попробует снова через минуту.",
    demoBanner: "Демо: настоящие сёла, а пожары и погода выдуманы. Так радар выглядит в жаркий ветреный августовский день.",
    villages: (n) => plural(n, "село", "села", "сёл"),
    leadRisk: (n) => `${n} ${plural(n, "село", "села", "сёл")}`,
    subRisk: (n, f) => `${n % 10 === 1 && n % 100 !== 11 ? "может" : "могут"} оказаться в зоне огня в ближайшие 3 часа. Активных пожаров: ${f}.`,
    leadCalm: "Сёлам ничего не угрожает",
    subCalm: (f) => `Активных пожаров: ${f}. Прогноз огня на 3 часа не доходит до сёл.`,
    subSnow: (f) => `Очагов на снимках: ${f}. Земля под снегом, огонь по степи не пойдёт.`,
    leadNone: "Активных пожаров нет",
    subNone: "Спутники NOAA-20 и NOAA-21 не видят очагов в Казахстане за последние сутки.",
    showDemo: "Показать демо", noVillages: "Ни одно село не попадает в зону прогноза.",
    near: "рядом", by: (t) => `к ${t}`, km: (d) => `${d} км`,
    hotspots: (n) => `${n} ${plural(n, "очаг", "очага", "очагов")}`,
    ago: (h) => (h < 1 ? "меньше часа назад" : `${Math.round(h)} ч назад`),
    industrial: "Промышленный источник тепла", outside: "За границей", back: "Все пожары",
    spread: (v) => `${v} км/ч`, stopped: { snow: "огонь стоит: снег", fuel: "огонь стоит" },
    facts: { seen: "Последний снимок", first: "Первый очаг", frp: "Мощность огня", area: "Площадь очагов" },
    threatsHere: "Сёла рядом с этим пожаром", noThreats: "Рядом с этим пожаром сёл нет.",
    model: "Скорость фронта по модели пастбищ CSIRO (Cheney и др., 1998): ветер, температура, влажность, сухость травы. Форма — эллипс по ветру. Отсчёт от последнего снимка спутника.",
    industrialNote: "Эта точка горячая несколько дней подряд. Скорее всего, факел или завод, а не пожар. Прогноз не строим.",
    wind: (v) => `ветер ${v}`, temp: (t) => `${t}°`, rh: (r) => `влажн. ${r}%`,
  },
  kk: {
    fire: "өрт", title: "Дала өрті радары",
    checkMe: "Менің орнымды тексеру", tgAlerts: "Telegram-дағы ескертулер", locating: "Орныңызды анықтап жатырмын…",
    noGeo: "Браузер геолокацияны бермеді. Орынға рұқсат беріңіз немесе ауылдың атын Telegram-ботқа жазыңыз.",
    mineSafe: "Сізден 50 км ішінде өрт жоқ.",
    mineEta: (at, d) => `Өрт сізге ${at} дейін жетуі мүмкін. Өрт ${d} км жерде.`,
    mineNear: (d) => `Өрт сізден ${d} км жерде. 3 сағаттық болжам мұнда жетпейді.`,
    mineFar: (d) => `Ең жақын өрт ${d} км жерде, болжам мұнда жетпейді.`, live: "Қазір", demo: "Демо", atRisk: "Қауіп төнген елді мекендер", fires: "Өрттер",
    disclaimer: "Спутник пен модель бойынша бағалау, ТЖМ-ді алмастырмайды. Өрт көрсеңіз — 112-ге қоңырау шалыңыз.", sources: "Деректер:",
    updated: (t) => `${t} жаңартылды`, loading: "Спутник деректері жүктелуде…",
    warming: "Спутниктен алғашқы жүктеу әлі жүріп жатыр. Бет бір минуттан кейін өзі жаңарады.",
    failed: "Сервер жауап бермеді. Байланысты тексеріңіз, бет бір минуттан кейін қайта тырысады.",
    demoBanner: "Демо: елді мекендер шын, ал өрт пен ауа райы ойдан алынған. Радар ыстық әрі желді тамыз күнінде осылай көрінеді.",
    villages: () => "елді мекен",
    leadRisk: (n) => `${n} елді мекен`,
    subRisk: (n, f) => `алдағы 3 сағатта өрт аймағына түсуі мүмкін. Белсенді өрттер: ${f}.`,
    leadCalm: "Елді мекендерге қауіп жоқ",
    subCalm: (f) => `Белсенді өрттер: ${f}. 3 сағаттық болжам елді мекендерге жетпейді.`,
    subSnow: (f) => `Суреттердегі ошақтар: ${f}. Жер қар астында, өрт далаға таралмайды.`,
    leadNone: "Белсенді өрт жоқ",
    subNone: "NOAA-20 және NOAA-21 спутниктері соңғы тәулікте Қазақстанда ошақ көрмейді.",
    showDemo: "Демоны көрсету", noVillages: "Болжам аймағына бірде-бір елді мекен түспейді.",
    near: "жақын", by: (t) => `${t} дейін`, km: (d) => `${d} км`,
    hotspots: (n) => `${n} ошақ`,
    ago: (h) => (h < 1 ? "бір сағаттан аз бұрын" : `${Math.round(h)} сағ бұрын`),
    industrial: "Өнеркәсіптік жылу көзі", outside: "Шекарадан тыс", back: "Барлық өрттер",
    spread: (v) => `${v} км/сағ`, stopped: { snow: "өрт тоқтаған: қар", fuel: "өрт тоқтаған" },
    facts: { seen: "Соңғы сурет", first: "Алғашқы ошақ", frp: "Өрт қуаты", area: "Ошақтар ауданы" },
    threatsHere: "Осы өрттің маңындағы елді мекендер", noThreats: "Бұл өрттің маңында елді мекен жоқ.",
    model: "Өрт шебінің жылдамдығы CSIRO жайылым моделі бойынша (Cheney және т.б., 1998): жел, температура, ылғалдылық, шөптің құрғақтығы. Пішіні — жел бойындағы эллипс. Есеп спутниктің соңғы суретінен басталады.",
    industrialNote: "Бұл нүкте бірнеше күн қатарынан ыстық. Бұл өрт емес, алау немесе зауыт болуы ықтимал. Болжам жасалмайды.",
    wind: (v) => `жел ${v}`, temp: (t) => `${t}°`, rh: (r) => `ылғ. ${r}%`,
  },
  en: {
    fire: "fire", title: "Steppe Fire Radar",
    checkMe: "Check my location", tgAlerts: "Alerts in Telegram", locating: "Finding your location…",
    noGeo: "The browser did not share a location. Allow location access, or send your village name to the Telegram bot.",
    mineSafe: "No fires within 50 km of you.",
    mineEta: (at, d) => `Fire may reach you by ${at}. It is ${d} km away.`,
    mineNear: (d) => `Fire ${d} km from you. The 3-hour forecast does not reach you.`,
    mineFar: (d) => `The nearest fire is ${d} km away; the forecast does not reach you.`, live: "Now", demo: "Demo", atRisk: "Villages at risk", fires: "Fires",
    disclaimer: "An estimate from satellites and a model, not a replacement for emergency services. If you see fire, call 112.", sources: "Data:",
    updated: (t) => `Updated at ${t}`, loading: "Loading satellite data…",
    warming: "The first satellite download is still running. The page will refresh itself in a minute.",
    failed: "The server did not answer. Check your connection; the page will retry in a minute.",
    demoBanner: "Demo: the villages are real, the fires and weather are made up. This is the radar on a hot, windy August afternoon.",
    villages: (n) => (n === 1 ? "village" : "villages"),
    leadRisk: (n) => `${n} ${n === 1 ? "village" : "villages"}`,
    subRisk: (n, f) => `could be inside the fire zone within 3 hours. Active fires: ${f}.`,
    leadCalm: "No village is in the fire's path",
    subCalm: (f) => `Active fires: ${f}. The 3-hour forecast does not reach any village.`,
    subSnow: (f) => `Hotspots on the images: ${f}. The ground is under snow, fire will not run across the steppe.`,
    leadNone: "No active fires",
    subNone: "NOAA-20 and NOAA-21 see no hotspots in Kazakhstan over the last 24 hours.",
    showDemo: "Show the demo", noVillages: "No village falls inside the forecast zone.",
    near: "nearby", by: (t) => `by ${t}`, km: (d) => `${d} km`,
    hotspots: (n) => `${n} ${n === 1 ? "hotspot" : "hotspots"}`,
    ago: (h) => (h < 1 ? "under an hour ago" : `${Math.round(h)} h ago`),
    industrial: "Industrial heat source", outside: "Across the border", back: "All fires",
    spread: (v) => `${v} km/h`, stopped: { snow: "not spreading: snow", fuel: "not spreading" },
    facts: { seen: "Latest image", first: "First hotspot", frp: "Fire power", area: "Hotspot area" },
    threatsHere: "Villages near this fire", noThreats: "There are no villages near this fire.",
    model: "Front speed from the CSIRO grassland model (Cheney et al., 1998): wind, temperature, humidity, grass dryness. Shape is an ellipse along the wind. Counted from the latest satellite pass.",
    industrialNote: "This spot has been hot for several days in a row. Most likely a gas flare or a plant, not a wildfire. No forecast is made.",
    wind: (v) => `wind ${v}`, temp: (t) => `${t}°`, rh: (r) => `RH ${r}%`,
  },
};

function plural(n, one, few, many) {
  const a = Math.abs(n) % 100, b = a % 10;
  if (a > 10 && a < 20) return many;
  if (b > 1 && b < 5) return few;
  if (b === 1) return one;
  return many;
}

const COLORS = { 1: "#b3161b", 2: "#e25a0c", 3: "#f0a30a" };
const LEVEL_HOUR = { critical: 1, high: 2, watch: 3 };

const state = {
  lang: ["kk", "ru", "en"].includes(new URLSearchParams(location.search).get("lang")) ? new URLSearchParams(location.search).get("lang") : readPref("sfr-lang", "ru"),
  source: new URLSearchParams(location.search).get("source") === "demo" ? "demo" : "live",
  snap: null,
  selected: null,
};

function readPref(key, fallback) {
  try { return localStorage.getItem(key) || fallback; } catch { return fallback; }
}
function writePref(key, value) {
  try { localStorage.setItem(key, value); } catch { /* private mode */ }
}

const $ = (sel) => document.querySelector(sel);
const t = () => T[state.lang] || T.ru;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// Kazakh uses a decimal comma and needs its own month names: ICU data for kk is incomplete in some browsers.
const KK_MONTHS = ["қаң", "ақп", "нау", "сәу", "мам", "мау", "шіл", "там", "қыр", "қаз", "қар", "жел"];
function num(v, digits = 1) {
  const locale = state.lang === "kk" ? "ru-RU" : LOCALES[state.lang];
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(v);
}
function clock(iso) {
  return new Intl.DateTimeFormat(LOCALES[state.lang], { timeZone: TZ, hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
}
function dayClock(iso) {
  if (state.lang === "kk") {
    const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: TZ, day: "numeric", month: "numeric" })
      .formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
    return `${p.day} ${KK_MONTHS[Number(p.month) - 1]}, ${clock(iso)}`;
  }
  return new Intl.DateTimeFormat(LOCALES[state.lang], { timeZone: TZ, day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
}
function placeName(p) {
  if (state.lang === "kk") return p.name_kk || p.name_ru || p.name;
  if (state.lang === "ru") return p.name_ru || p.name_kk || p.name;
  return p.name;
}
function regionName(r) {
  if (!r) return t().outside;
  return state.lang === "kk" ? r.name_kk : state.lang === "ru" ? r.name_ru : r.name_en;
}
function arrow(bearing, cls = "arrow") {
  return `<svg class="${cls}" viewBox="0 0 24 24" style="transform: rotate(${Math.round(bearing)}deg)" aria-hidden="true"><path d="M12 20V4M6 10l6-6 6 6"/></svg>`;
}

/* ---------- map ---------- */
const KZ = [[40.6, 46.5], [55.4, 87.3]];
const map = L.map("map", { zoomControl: false, attributionControl: true, minZoom: 3 }).fitBounds(KZ);
L.control.zoom({ position: "topright" }).addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 14,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);
map.createPane("timeLabels").style.zIndex = 660;
const borderLayer = L.layerGroup().addTo(map);
const fireLayer = L.layerGroup().addTo(map);
map.on("zoomend", () => drawFires());

fetch("/api/border").then((r) => r.json()).then((g) => {
  L.geoJSON(g, { interactive: false, style: { color: "#24301f", weight: 1.6, fill: false, dashArray: "6 4", opacity: 0.7 } }).addTo(borderLayer);
}).catch(() => {});
fetch("/api/regions").then((r) => r.json()).then((g) => {
  L.geoJSON(g, { interactive: false, style: { color: "#56614e", weight: 0.7, fill: false, opacity: 0.45 } }).addTo(borderLayer);
}).catch(() => {});

function farthestPoint(ring, lat, lon) {
  let best = ring[0], bestD = -1;
  const k = Math.cos((lat * Math.PI) / 180);
  for (const [x, y] of ring) {
    const d = ((x - lon) * k) ** 2 + (y - lat) ** 2;
    if (d > bestD) { bestD = d; best = [x, y]; }
  }
  return [best[1], best[0]];
}

function drawFires() {
  fireLayer.clearLayers();
  const snap = state.snap;
  if (!snap) return;
  for (const fire of snap.fires) {
    const focused = !state.selected || state.selected === fire.id;
    for (const cone of [...fire.cones].reverse()) {
      const color = COLORS[cone.hour];
      L.polygon(cone.ring.map(([x, y]) => [y, x]), {
        color, weight: 1.5, fillColor: color, fillOpacity: focused ? 0.22 : 0.08, opacity: focused ? 0.9 : 0.35,
      }).on("click", () => openFire(fire.id)).addTo(fireLayer);
      if (focused && fire.cones.length && !fire.stopped_by && map.getZoom() >= 7) {
        L.marker(farthestPoint(cone.ring, fire.lat, fire.lon), {
          interactive: false, pane: "timeLabels",
          icon: L.divIcon({ className: "", html: `<span class="cone-label h${cone.hour}">${esc(clock(cone.at))}</span>`, iconSize: [0, 0] }),
        }).addTo(fireLayer);
      }
    }
    for (const h of fire.hotspots) {
      L.circleMarker([h.lat, h.lon], {
        radius: 2.5 + Math.min(5, Math.sqrt(h.frp) / 2),
        color: fire.industrial ? "#3f5c73" : "#fff", weight: 1,
        fillColor: fire.industrial ? "#3f5c73" : "#b3161b", fillOpacity: 0.95,
      }).on("click", () => openFire(fire.id)).addTo(fireLayer);
    }
    const zoom = map.getZoom();
    if (zoom < 8) {
      const color = { critical: COLORS[1], high: COLORS[2], watch: COLORS[3], industrial: "#3f5c73" }[fire.level] || "#56614e";
      L.circleMarker([fire.lat, fire.lon], { radius: fire.level === "none" || fire.industrial ? 7 : 11, color, weight: 3, fillColor: color, fillOpacity: 0.18 })
        .on("click", () => openFire(fire.id)).addTo(fireLayer);
    }
    if (!focused) continue;
    for (const v of fire.threats) {
      const hour = LEVEL_HOUR[v.level];
      const color = hour ? COLORS[hour] : "#7a6a3c";
      L.circleMarker([v.lat, v.lon], { radius: hour ? 6 : 4, color: "#24301f", weight: 1.5, fillColor: color, fillOpacity: 1 })
        .bindTooltip(`<span class="vlabel">${esc(placeName(v))}</span>`, { permanent: !!hour && zoom >= 8, direction: "right", offset: [8, 0], className: "vtip" })
        .addTo(fireLayer);
    }
  }
}

/* ---------- panel ---------- */
function allThreats() {
  const out = [];
  for (const f of state.snap?.fires || []) for (const v of f.threats) out.push({ ...v, fire: f });
  const rank = { critical: 0, high: 1, watch: 2, near: 3 };
  return out.sort((a, b) => rank[a.level] - rank[b.level] || a.distance_km - b.distance_km).slice(0, 60);
}

function renderSummary() {
  const s = state.snap, L10n = t();
  const box = $("#summary");
  const fires = s.fires.filter((f) => !f.industrial);
  const atRisk = allThreats().filter((v) => v.level !== "near").length;
  const allStopped = fires.length > 0 && fires.every((f) => f.stopped_by);
  if (atRisk) {
    box.innerHTML = `<p class="lead num">${esc(L10n.leadRisk(atRisk))}</p><p class="sub">${esc(L10n.subRisk(atRisk, fires.length))}</p>`;
  } else if (fires.length) {
    box.innerHTML = `<p class="lead calm">${esc(L10n.leadCalm)}</p><p class="sub">${esc(allStopped ? L10n.subSnow(fires.length) : L10n.subCalm(fires.length))}</p>`;
  } else {
    box.innerHTML = `<p class="lead calm">${esc(L10n.leadNone)}</p><p class="sub">${esc(L10n.subNone)}</p>
      ${state.source === "live" ? `<p class="actions"><button class="btn" id="to-demo">${esc(L10n.showDemo)}</button></p>` : ""}`;
    $("#to-demo")?.addEventListener("click", () => setSource("demo"));
  }
}

function etaCell(v) {
  const L10n = t();
  if (v.level === "near") return `<span class="eta near">${esc(L10n.near)}</span>`;
  const at = new Date(new Date(v.fire.last_seen).getTime() + v.eta_hours * 3600e3).toISOString();
  return `<span class="eta ${v.level}">+${v.eta_hours}${state.lang === "en" ? "h" : state.lang === "kk" ? " сағ" : " ч"}<small>${esc(L10n.by(clock(at)))}</small></span>`;
}

function renderList() {
  const L10n = t();
  const threats = allThreats();
  $("#villages").innerHTML = threats.length
    ? threats.map((v, i) => `<li><button class="village" data-fire="${esc(v.fire.id)}" data-i="${i}">
        ${etaCell(v)}
        <span><span class="name">${esc(placeName(v))}</span><br><span class="where">${esc(regionName(v.fire.region))}</span></span>
        <span class="km">${esc(L10n.km(num(v.distance_km)))}</span></button></li>`).join("")
    : `<li class="empty">${esc(L10n.noVillages)}</li>`;
  $("#fires").innerHTML = state.snap.fires.map((f) => {
    const step = f.steps[0];
    const right = f.industrial ? "" : f.stopped_by
      ? `<span class="wind">${esc(L10n.stopped[f.stopped_by])}</span>`
      : step ? `<span class="wind">${arrow(step.weather.wind_from_deg + 180)}${esc(L10n.spread(num(step.ros_kmh)))}</span>` : "";
    return `<li><button class="fire" data-fire="${esc(f.id)}">
      <span class="dot ${esc(f.level)}"></span>
      <span><span class="title">${esc(f.industrial ? L10n.industrial : regionName(f.region))}</span><br>
      <span class="meta">${esc(L10n.hotspots(f.hotspot_count))}, ${esc(L10n.ago(f.age_hours))}</span></span>
      ${right}</button></li>`;
  }).join("");
  document.querySelectorAll("[data-fire]").forEach((el) => el.addEventListener("click", () => {
    const v = el.dataset.i != null ? threats[Number(el.dataset.i)] : null;
    openFire(el.dataset.fire, v);
  }));
}

function renderDetail(fire) {
  const L10n = t();
  const hours = fire.steps.map((s) => `<div class="hour">
      <span class="band"></span><span class="at">${esc(clock(s.at))}</span>
      <span class="ros">${esc(L10n.fire)} ${esc(L10n.spread(num(s.ros_kmh)))}</span>
      <span class="wx">${arrow(s.weather.wind_from_deg + 180)}${esc(L10n.wind(Math.round(s.weather.wind_kmh)))}</span>
      <span class="wx">${esc(L10n.temp(Math.round(s.weather.temp_c)))}, ${esc(L10n.rh(s.weather.rh))}</span></div>`).join("");
  const threats = fire.threats.slice(0, 30);
  $("#detail-view").innerHTML = `<div class="detail">
    <button class="back" id="back">← ${esc(L10n.back)}</button>
    <h2>${esc(fire.industrial ? L10n.industrial : regionName(fire.region))}</h2>
    <p class="meta">${esc(L10n.hotspots(fire.hotspot_count))}, ${esc(L10n.ago(fire.age_hours))}${fire.stopped_by ? ", " + esc(L10n.stopped[fire.stopped_by]) : ""}</p>
    ${fire.industrial ? `<p class="model-note">${esc(L10n.industrialNote)}</p>` : `<div class="hours">${hours}</div>`}
    <dl class="facts">
      <div><dt>${esc(L10n.facts.seen)}</dt><dd>${esc(dayClock(fire.last_seen))}</dd></div>
      <div><dt>${esc(L10n.facts.first)}</dt><dd>${esc(dayClock(fire.first_seen))}</dd></div>
      <div><dt>${esc(L10n.facts.frp)}</dt><dd>${esc(num(fire.frp_mw, 0))} MW</dd></div>
      <div><dt>${esc(L10n.facts.area)}</dt><dd>${esc(num(fire.area_km2))} km²</dd></div>
    </dl>
    ${fire.industrial ? "" : `<h3 class="section-title">${esc(L10n.threatsHere)}</h3>
    <ol class="villages">${threats.length ? threats.map((v) => `<li><div class="village">${etaCell({ ...v, fire })}
      <span><span class="name">${esc(placeName(v))}</span></span><span class="km">${esc(L10n.km(num(v.distance_km)))}</span></div></li>`).join("") : `<li class="empty">${esc(L10n.noThreats)}</li>`}</ol>
    <p class="model-note">${esc(L10n.model)}</p>`}
  </div>`;
  $("#back").addEventListener("click", closeFire);
}

function openFire(id, village) {
  const fire = state.snap.fires.find((f) => f.id === id);
  if (!fire) return;
  state.selected = id;
  const url = new URL(location.href);
  url.searchParams.set("fire", id);
  history.replaceState(null, "", url);
  renderDetail(fire);
  $("#list-view").hidden = true;
  $("#summary").hidden = true;
  $("#detail-view").hidden = false;
  $("#panel").scrollTop = 0;
  drawFires();
  const outer = fire.cones.at(-1);
  if (village) map.flyTo([village.lat, village.lon], 11, { duration: 0.8 });
  else if (outer) map.flyToBounds(outer.ring.map(([x, y]) => [y, x]), { padding: [40, 40], maxZoom: 11, duration: 0.8 });
  else map.flyTo([fire.lat, fire.lon], 10, { duration: 0.8 });
}

function closeFire() {
  state.selected = null;
  const url = new URL(location.href);
  if (url.searchParams.has("fire")) { url.searchParams.delete("fire"); history.replaceState(null, "", url); }
  $("#detail-view").hidden = true;
  $("#summary").hidden = false;
  $("#list-view").hidden = false;
  drawFires();
}

function applyStatic() {
  const L10n = t();
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = L10n[el.dataset.i18n]; });
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
  let meMarker = null;
async function checkMe() {
  const out = $("#mine-result"), L10n = t();
  out.hidden = false;
  out.className = "mine-result";
  out.textContent = L10n.locating;
  if (!("geolocation" in navigator)) { out.textContent = L10n.noGeo; return; }
  navigator.geolocation.getCurrentPosition(async (pos) => {
    const { latitude: lat, longitude: lon } = pos.coords;
    if (meMarker) meMarker.remove();
    meMarker = L.circleMarker([lat, lon], { pane: "timeLabels", radius: 8, color: "#fff", weight: 3, fillColor: "#1f5fbf", fillOpacity: 1 }).addTo(map);
    try {
      const r = await fetch(`/api/check?lat=${lat.toFixed(4)}&lon=${lon.toFixed(4)}&source=${state.source}`);
      if (!r.ok) throw new Error(r.status);
      const res = await r.json();
      const top = res.fires[0];
      const words = t();
      if (!top) out.textContent = words.mineSafe;
      else if (top.eta_at) out.textContent = words.mineEta(clock(top.eta_at), num(top.distance_km));
      else if (top.level === "near") out.textContent = words.mineNear(num(top.distance_km));
      else out.textContent = words.mineFar(num(top.distance_km));
      out.classList.add(top ? top.level : "none");
      map.flyTo([lat, lon], top ? 12 : 8, { duration: 0.8 });
    } catch {
      out.textContent = t().failed;
    }
  }, () => { out.textContent = t().noGeo; }, { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 });
}
$("#check-me").addEventListener("click", checkMe);
fetch("/api/config").then((r) => r.json()).then((c) => {
  if (!c.telegram_bot) return;
  const a = $("#tg-link");
  a.href = `https://t.me/${encodeURIComponent(c.telegram_bot)}`;
  a.hidden = false;
}).catch(() => {});

document.querySelectorAll("[data-source]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.source === state.source)));
  document.title = L10n.title;
}

function render() {
  applyStatic();
  const s = state.snap, L10n = t();
  const banner = $("#banner");
  if (!s) return;
  $("#updated").textContent = L10n.updated(dayClock(s.generated_at));
  banner.hidden = s.source !== "demo";
  banner.textContent = s.source === "demo" ? L10n.demoBanner : "";
  renderSummary();
  renderList();
  const sel = state.selected && s.fires.find((f) => f.id === state.selected);
  if (sel) renderDetail(sel); else closeFire();
  drawFires();
}

async function load() {
  const L10n = t();
  try {
    const r = await fetch(`/api/snapshot?source=${state.source}`);
    if (r.status === 503) {
      $("#summary").innerHTML = `<p class="sub">${esc(L10n.warming)}</p>`;
      setTimeout(load, 60e3);
      return;
    }
    if (!r.ok) throw new Error(r.status);
    state.snap = await r.json();
    if (state.selected && !state.snap.fires.some((f) => f.id === state.selected)) state.selected = null;
    const wanted = state.opened ? null : new URLSearchParams(location.search).get("fire");
    render();
    if (wanted) { state.opened = true; openFire(wanted); }
  } catch {
    $("#summary").innerHTML = `<p class="sub">${esc(L10n.failed)}</p>`;
    setTimeout(load, 60e3);
  }
}

function setSource(source) {
  state.source = source;
  state.selected = null;
  const url = new URL(location.href);
  if (source === "demo") url.searchParams.set("source", "demo"); else url.searchParams.delete("source");
  url.searchParams.delete("fire");
  history.replaceState(null, "", url);
  applyStatic();
  map.fitBounds(KZ);
  load();
}

document.querySelectorAll("[data-source]").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.source)));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
  state.lang = b.dataset.lang;
  writePref("sfr-lang", state.lang);
  render();
}));
$("#grab").addEventListener("click", () => $("#panel").classList.toggle("open"));

applyStatic();
$("#summary").innerHTML = `<p class="sub">${esc(t().loading)}</p>`;
load();
setInterval(() => { if (state.source === "live") load(); }, 5 * 60e3);
