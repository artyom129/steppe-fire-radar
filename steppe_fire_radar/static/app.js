"use strict";

const TZ = "Asia/Almaty"; // Kazakhstan uses one time zone, UTC+5, since March 2024
const LOCALES = { kk: "kk-KZ", ru: "ru-RU", en: "en-GB" };

const T = {
  ru: {
    title: "Радар степных пожаров", fire: "огонь", live: "Сейчас", demo: "Демо", replay: "2023",
    atRisk: "Сёла под угрозой", fires: "Пожары",
    checkMe: "Проверить моё место", tgAlerts: "Оповещения в Telegram", locating: "Определяю место…",
    noGeo: "Браузер не дал геопозицию. Разрешите доступ к местоположению или напишите село боту в Telegram.",
    mineSafe: "В 50 км от вас пожаров нет.",
    mineEta: (at, d) => `Огонь может дойти до вас к ${at}. Пожар в ${d} км.`,
    mineNear: (d) => `Пожар в ${d} км от вас. Прогноз на 12 часов сюда не доходит.`,
    mineFar: (d) => `Ближайший пожар в ${d} км, прогноз сюда не доходит.`,
    disclaimer: "Оценка по спутникам и модели, не замена МЧС. Видите огонь — звоните 112.", sources: "Данные:",
    updated: (t) => `Обновлено в ${t}`, loading: "Загружаю спутниковые данные…",
    warming: "Первая загрузка со спутников ещё идёт. Обновлю страницу сама через минуту.",
    failed: "Сервер не ответил. Проверьте соединение, страница попробует снова через минуту.",
    demoBanner: "Демо: настоящие сёла, а пожары и погода выдуманы. Так радар выглядит в жаркий ветреный августовский день.",
    leadRisk: (n) => `${n} ${plural(n, "село", "села", "сёл")}`,
    subRisk: (n, f) => `${n % 10 === 1 && n % 100 !== 11 ? "может" : "могут"} оказаться в зоне огня в ближайшие 12 часов. Активных пожаров: ${f}.`,
    leadCalm: "Сёлам ничего не угрожает",
    subCalm: (f) => `Активных пожаров: ${f}. Прогноз огня на 12 часов не доходит до сёл.`,
    subSnow: (f) => `Очагов на снимках: ${f}. Земля под снегом, огонь по степи не пойдёт.`,
    leadNone: "Активных пожаров нет",
    subNone: "Спутники NOAA-20 и NOAA-21 не видят очагов в Казахстане за последние сутки.",
    showDemo: "Показать демо", showReplay: "Пожар 2023 года", noVillages: "Ни одно село не попадает в зону прогноза.",
    near: "рядом", by: (t) => `к ${t}`, km: (d) => `${d} км`, h: "ч",
    hotspots: (n) => `${n} ${plural(n, "очаг", "очага", "очагов")}`,
    ago: (h) => (h < 1 ? "меньше часа назад" : `${Math.round(h)} ч назад`),
    industrial: "Промышленный источник тепла", outside: "За границей", back: "Все пожары",
    spread: (v) => `${v} км/ч`, stopped: { snow: "огонь стоит: снег", fuel: "огонь стоит" },
    facts: { seen: "Последний снимок", first: "Первый очаг", frp: "Мощность огня", area: "Площадь очагов", curing: "Сухость травы" },
    curingSat: (v, d) => `${v}%, по снимку MODIS от ${d}`, curingCal: (v) => `${v}%, по календарю`, curingFixed: (v) => `${v}%, задано`,
    threatsHere: "Сёла рядом с этим пожаром", noThreats: "Рядом с этим пожаром сёл нет.",
    model: "Скорость фронта по модели пастбищ CSIRO (Cheney и др., 1998): ветер, температура, влажность, сухость травы. Форма — эллипс по ветру. Зоны на 1, 3, 6 и 12 часов от последнего снимка: следующий пролёт спутника бывает через 11 часов.",
    industrialNote: "Эта точка горячая несколько дней подряд. Скорее всего, факел или завод, а не пожар. Прогноз не строим.",
    wind: (v) => `ветер ${v}`, temp: (t) => `${t}°`, rh: (r) => `влажн. ${r}%`,
    rp: {
      banner: "Повтор: настоящие снимки спутников и погода тех дней. Радар смотрит только на то, что было известно на момент каждого пролёта.",
      facts: "Начался 8 июня 2023 в резервате «Семей орманы». Сгорело 63 333 га, погибли 14 человек.",
      fuelCalendar: "По календарю", fuelSatellite: "По спутнику", fuelDry: "Полностью сухая", fuelLabel: "Сухость травы",
      lead: (w, n) => `${w} из ${n}`,
      leadSub: (n) => `сёл, до которых дошёл огонь, радар предупредил бы заранее`,
      median: (h, adj) => `Упреждение: ${h} ч от пролёта спутника, около ${adj} ч с учётом задержки публикации FIRMS.`,
      noLead: "Ни одно село не попало в зону прогноза раньше, чем до него дошёл огонь.",
      unseen: (n) => `${n} ${plural(n, "село", "села", "сёл")} спутник впервые увидел уже горящими: предупредить было нечем.`,
      falseAlarms: (n) => `Ложных тревог: ${n} (село было в зоне, но огонь до него не дошёл).`,
      experiments: "Что меняли", colHorizon: "Зоны", colFuel: "Трава", colWarned: "Заранее", colFalse: "Ложные",
      fuelMonth: "по календарю", fuelSat: "по спутнику", fuelCured: "сухая",
      outcomes: "Сёла, до которых дошёл огонь",
      outcome: { warned: (h) => `за ${h} ч`, missed: "пропуск", unseen: "сразу у села" },
      reachedAt: (t) => `огонь у села: ${t}`,
      pass: (i, n) => `пролёт ${i} из ${n}`, play: "Воспроизвести", pause: "Пауза",
      inZones: (n) => `Сейчас в зонах: ${n} ${plural(n, "село", "села", "сёл")}`,
      computing: "Повтор ещё считается на сервере, около минуты. Обновлю сама.",
    },
  },
  kk: {
    title: "Дала өрті радары", fire: "өрт", live: "Қазір", demo: "Демо", replay: "2023",
    atRisk: "Қауіп төнген елді мекендер", fires: "Өрттер",
    checkMe: "Менің орнымды тексеру", tgAlerts: "Telegram-дағы ескертулер", locating: "Орныңызды анықтап жатырмын…",
    noGeo: "Браузер геолокацияны бермеді. Орынға рұқсат беріңіз немесе ауылдың атын Telegram-ботқа жазыңыз.",
    mineSafe: "Сізден 50 км ішінде өрт жоқ.",
    mineEta: (at, d) => `Өрт сізге ${at} дейін жетуі мүмкін. Өрт ${d} км жерде.`,
    mineNear: (d) => `Өрт сізден ${d} км жерде. 12 сағаттық болжам мұнда жетпейді.`,
    mineFar: (d) => `Ең жақын өрт ${d} км жерде, болжам мұнда жетпейді.`,
    disclaimer: "Спутник пен модель бойынша бағалау, ТЖМ-ді алмастырмайды. Өрт көрсеңіз — 112-ге қоңырау шалыңыз.", sources: "Деректер:",
    updated: (t) => `${t} жаңартылды`, loading: "Спутник деректері жүктелуде…",
    warming: "Спутниктен алғашқы жүктеу әлі жүріп жатыр. Бет бір минуттан кейін өзі жаңарады.",
    failed: "Сервер жауап бермеді. Байланысты тексеріңіз, бет бір минуттан кейін қайта тырысады.",
    demoBanner: "Демо: елді мекендер шын, ал өрт пен ауа райы ойдан алынған. Радар ыстық әрі желді тамыз күнінде осылай көрінеді.",
    leadRisk: (n) => `${n} елді мекен`,
    subRisk: (n, f) => `алдағы 12 сағатта өрт аймағына түсуі мүмкін. Белсенді өрттер: ${f}.`,
    leadCalm: "Елді мекендерге қауіп жоқ",
    subCalm: (f) => `Белсенді өрттер: ${f}. 12 сағаттық болжам елді мекендерге жетпейді.`,
    subSnow: (f) => `Суреттердегі ошақтар: ${f}. Жер қар астында, өрт далаға таралмайды.`,
    leadNone: "Белсенді өрт жоқ",
    subNone: "NOAA-20 және NOAA-21 спутниктері соңғы тәулікте Қазақстанда ошақ көрмейді.",
    showDemo: "Демоны көрсету", showReplay: "2023 жылғы өрт", noVillages: "Болжам аймағына бірде-бір елді мекен түспейді.",
    near: "жақын", by: (t) => `${t} дейін`, km: (d) => `${d} км`, h: "сағ",
    hotspots: (n) => `${n} ошақ`,
    ago: (h) => (h < 1 ? "бір сағаттан аз бұрын" : `${Math.round(h)} сағ бұрын`),
    industrial: "Өнеркәсіптік жылу көзі", outside: "Шекарадан тыс", back: "Барлық өрттер",
    spread: (v) => `${v} км/сағ`, stopped: { snow: "өрт тоқтаған: қар", fuel: "өрт тоқтаған" },
    facts: { seen: "Соңғы сурет", first: "Алғашқы ошақ", frp: "Өрт қуаты", area: "Ошақтар ауданы", curing: "Шөптің құрғақтығы" },
    curingSat: (v, d) => `${v}%, MODIS суреті бойынша (${d})`, curingCal: (v) => `${v}%, күнтізбе бойынша`, curingFixed: (v) => `${v}%, берілген`,
    threatsHere: "Осы өрттің маңындағы елді мекендер", noThreats: "Бұл өрттің маңында елді мекен жоқ.",
    model: "Өрт шебінің жылдамдығы CSIRO жайылым моделі бойынша (Cheney және т.б., 1998): жел, температура, ылғалдылық, шөптің құрғақтығы. Пішіні — жел бойындағы эллипс. Аймақтар соңғы суреттен 1, 3, 6 және 12 сағатқа: спутник келесі рет 11 сағаттан кейін өтуі мүмкін.",
    industrialNote: "Бұл нүкте бірнеше күн қатарынан ыстық. Бұл өрт емес, алау немесе зауыт болуы ықтимал. Болжам жасалмайды.",
    wind: (v) => `жел ${v}`, temp: (t) => `${t}°`, rh: (r) => `ылғ. ${r}%`,
    rp: {
      banner: "Қайталау: спутниктің шын суреттері және сол күндердің ауа райы. Радар әр өту сәтінде белгілі болған деректерді ғана көреді.",
      facts: "2023 жылғы 8 маусымда «Семей орманы» резерватында басталды. 63 333 га өртеніп, 14 адам қаза тапты.",
      fuelCalendar: "Күнтізбе бойынша", fuelSatellite: "Спутник бойынша", fuelDry: "Толық құрғақ", fuelLabel: "Шөптің құрғақтығы",
      lead: (w, n) => `${n} ауылдың ${w}`,
      leadSub: () => `өрт жеткен ауылдардың қаншасына радар алдын ала ескертер еді`,
      median: (h, adj) => `Алдын ала ескерту: спутник өткеннен ${h} сағ, FIRMS жариялау кідірісін ескерсек шамамен ${adj} сағ.`,
      noLead: "Өрт жеткенге дейін бірде-бір ауыл болжам аймағына түспеді.",
      unseen: (n) => `${n} ауылды спутник алғаш рет жанып жатқанда көрді: ескертуге мүмкіндік болмады.`,
      falseAlarms: (n) => `Жалған дабылдар: ${n} (ауыл аймақта болды, бірақ өрт жетпеді).`,
      experiments: "Не өзгерттік", colHorizon: "Аймақтар", colFuel: "Шөп", colWarned: "Алдын ала", colFalse: "Жалған",
      fuelMonth: "күнтізбе", fuelSat: "спутник", fuelCured: "құрғақ",
      outcomes: "Өрт жеткен ауылдар",
      outcome: { warned: (h) => `${h} сағ бұрын`, missed: "өткізілді", unseen: "бірден ауылда" },
      reachedAt: (t) => `өрт ауылда: ${t}`,
      pass: (i, n) => `${n} өтудің ${i}-сі`, play: "Ойнату", pause: "Кідірту",
      inZones: (n) => `Қазір аймақтарда: ${n} ауыл`,
      computing: "Қайталау серверде әлі есептелуде, шамамен бір минут. Өзім жаңартамын.",
    },
  },
  en: {
    title: "Steppe Fire Radar", fire: "fire", live: "Now", demo: "Demo", replay: "2023",
    atRisk: "Villages at risk", fires: "Fires",
    checkMe: "Check my location", tgAlerts: "Alerts in Telegram", locating: "Finding your location…",
    noGeo: "The browser did not share a location. Allow location access, or send your village name to the Telegram bot.",
    mineSafe: "No fires within 50 km of you.",
    mineEta: (at, d) => `Fire may reach you by ${at}. It is ${d} km away.`,
    mineNear: (d) => `Fire ${d} km from you. The 12-hour forecast does not reach you.`,
    mineFar: (d) => `The nearest fire is ${d} km away; the forecast does not reach you.`,
    disclaimer: "An estimate from satellites and a model, not a replacement for emergency services. If you see fire, call 112.", sources: "Data:",
    updated: (t) => `Updated at ${t}`, loading: "Loading satellite data…",
    warming: "The first satellite download is still running. The page will refresh itself in a minute.",
    failed: "The server did not answer. Check your connection; the page will retry in a minute.",
    demoBanner: "Demo: the villages are real, the fires and weather are made up. This is the radar on a hot, windy August afternoon.",
    leadRisk: (n) => `${n} ${n === 1 ? "village" : "villages"}`,
    subRisk: (n, f) => `could be inside the fire zone within 12 hours. Active fires: ${f}.`,
    leadCalm: "No village is in the fire's path",
    subCalm: (f) => `Active fires: ${f}. The 12-hour forecast does not reach any village.`,
    subSnow: (f) => `Hotspots on the images: ${f}. The ground is under snow, fire will not run across the steppe.`,
    leadNone: "No active fires",
    subNone: "NOAA-20 and NOAA-21 see no hotspots in Kazakhstan over the last 24 hours.",
    showDemo: "Show the demo", showReplay: "The 2023 fire", noVillages: "No village falls inside the forecast zone.",
    near: "nearby", by: (t) => `by ${t}`, km: (d) => `${d} km`, h: "h",
    hotspots: (n) => `${n} ${n === 1 ? "hotspot" : "hotspots"}`,
    ago: (h) => (h < 1 ? "under an hour ago" : `${Math.round(h)} h ago`),
    industrial: "Industrial heat source", outside: "Across the border", back: "All fires",
    spread: (v) => `${v} km/h`, stopped: { snow: "not spreading: snow", fuel: "not spreading" },
    facts: { seen: "Latest image", first: "First hotspot", frp: "Fire power", area: "Hotspot area", curing: "Grass dryness" },
    curingSat: (v, d) => `${v}%, from the MODIS image of ${d}`, curingCal: (v) => `${v}%, by month`, curingFixed: (v) => `${v}%, fixed`,
    threatsHere: "Villages near this fire", noThreats: "There are no villages near this fire.",
    model: "Front speed from the CSIRO grassland model (Cheney et al., 1998): wind, temperature, humidity, grass dryness. Shape is an ellipse along the wind. Zones for 1, 3, 6 and 12 hours after the latest image: the next satellite pass can be 11 hours away.",
    industrialNote: "This spot has been hot for several days in a row. Most likely a gas flare or a plant, not a wildfire. No forecast is made.",
    wind: (v) => `wind ${v}`, temp: (t) => `${t}°`, rh: (r) => `RH ${r}%`,
    rp: {
      banner: "Replay: real satellite images and the weather of those days. At each pass the radar sees only what was known at that moment.",
      facts: "Started on 8 June 2023 in the Semey Ormany reserve. 63,333 ha burned and 14 people died.",
      fuelCalendar: "By month", fuelSatellite: "By satellite", fuelDry: "Fully dry", fuelLabel: "Grass dryness",
      lead: (w, n) => `${w} of ${n}`,
      leadSub: () => `villages the fire reached would have been warned in advance`,
      median: (h, adj) => `Lead time: ${h} h from the satellite pass, about ${adj} h after the FIRMS publishing delay.`,
      noLead: "No village was inside a forecast zone before the fire reached it.",
      unseen: (n) => `${n} ${n === 1 ? "village was" : "villages were"} first seen by the satellite already burning: no warning was possible.`,
      falseAlarms: (n) => `False alarms: ${n} (the village was in a zone, but the fire never reached it).`,
      experiments: "What we changed", colHorizon: "Zones", colFuel: "Grass", colWarned: "Warned", colFalse: "False",
      fuelMonth: "by month", fuelSat: "satellite", fuelCured: "dry",
      outcomes: "Villages the fire reached",
      outcome: { warned: (h) => `${h} h ahead`, missed: "missed", unseen: "first seen there" },
      reachedAt: (t) => `fire at village: ${t}`,
      pass: (i, n) => `pass ${i} of ${n}`, play: "Play", pause: "Pause",
      inZones: (n) => `In zones now: ${n} ${n === 1 ? "village" : "villages"}`,
      computing: "The replay is still being computed on the server, about a minute. I will refresh by myself.",
    },
  },
};

function plural(n, one, few, many) {
  const a = Math.abs(n) % 100, b = a % 10;
  if (a > 10 && a < 20) return many;
  if (b > 1 && b < 5) return few;
  if (b === 1) return one;
  return many;
}

// zones: +1 h, +3 h, +6 h, +12 h
const COLORS = { 1: "#b3161b", 3: "#e25a0c", 6: "#f0a30a", 12: "#c9a13b" };
const LEVEL_HOUR = { critical: 1, high: 3, watch: 6, later: 12 };
const RANK = { critical: 0, high: 1, watch: 2, later: 3, near: 4 };
const SOURCES = ["live", "demo", "replay"];

const params = new URLSearchParams(location.search);
const state = {
  lang: ["kk", "ru", "en"].includes(params.get("lang")) ? params.get("lang") : readPref("sfr-lang", "ru"),
  source: SOURCES.includes(params.get("source")) ? params.get("source") : "live",
  snap: null,
  selected: null,
  opened: false,
  replay: { data: null, variant: "satellite", idx: 0, timer: null },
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
const burnLayer = L.layerGroup().addTo(map); // replay: everything seen so far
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
  const zoom = map.getZoom();
  for (const fire of snap.fires) {
    const focused = !state.selected || state.selected === fire.id;
    for (const cone of [...fire.cones].reverse()) {
      const color = COLORS[cone.hour] || COLORS[12];
      L.polygon(cone.ring.map(([x, y]) => [y, x]), {
        color, weight: 1.5, fillColor: color, fillOpacity: focused ? 0.18 : 0.06, opacity: focused ? 0.9 : 0.35,
      }).on("click", () => openFire(fire.id)).addTo(fireLayer);
      // close up every zone gets its time; further out only the outer one, so labels do not pile up
      const labelled = (zoom >= 10 || cone.hour === fire.cones.at(-1).hour) && (state.source !== "replay" || fire.hotspot_count >= 10);
      if (focused && !fire.stopped_by && zoom >= 7 && labelled) {
        L.marker(farthestPoint(cone.ring, fire.lat, fire.lon), {
          interactive: false, pane: "timeLabels",
          icon: L.divIcon({ className: "", html: `<span class="cone-label h${cone.hour}">${esc(clock(cone.at))}</span>`, iconSize: [0, 0] }),
        }).addTo(fireLayer);
      }
    }
    for (const h of fire.hotspots || []) {
      L.circleMarker([h.lat, h.lon], {
        radius: 2.5 + Math.min(5, Math.sqrt(h.frp) / 2),
        color: fire.industrial ? "#3f5c73" : "#fff", weight: 1,
        fillColor: fire.industrial ? "#3f5c73" : "#b3161b", fillOpacity: 0.95,
      }).on("click", () => openFire(fire.id)).addTo(fireLayer);
    }
    if (zoom < 8) {
      const color = fire.industrial ? "#3f5c73" : COLORS[LEVEL_HOUR[fire.level]] || "#56614e";
      L.circleMarker([fire.lat, fire.lon], { radius: fire.level === "none" || fire.industrial ? 7 : 11, color, weight: 3, fillColor: color, fillOpacity: 0.18 })
        .on("click", () => openFire(fire.id)).addTo(fireLayer);
    }
    if (!focused) continue;
    for (const v of fire.threats) {
      const hour = LEVEL_HOUR[v.level];
      const color = hour ? COLORS[hour] : "#7a6a3c";
      L.circleMarker([v.lat, v.lon], { radius: hour ? 6 : 4, color: "#24301f", weight: 1.5, fillColor: color, fillOpacity: 1 })
        .bindTooltip(`<span class="vlabel">${esc(placeName(v))}</span>`, { permanent: !!hour && zoom >= 9, direction: "right", offset: [8, 0], className: "vtip" })
        .addTo(fireLayer);
    }
  }
}

/* ---------- panel: live and demo ---------- */
function allThreats() {
  const out = [];
  for (const f of state.snap?.fires || []) for (const v of f.threats) out.push({ ...v, fire: f });
  return out.sort((a, b) => RANK[a.level] - RANK[b.level] || a.distance_km - b.distance_km).slice(0, 60);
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
      ${state.source === "live" ? `<p class="actions"><button class="btn" data-go="demo">${esc(L10n.showDemo)}</button> <button class="btn ghost" data-go="replay">${esc(L10n.showReplay)}</button></p>` : ""}`;
    box.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.go)));
  }
}

function etaCell(v) {
  const L10n = t();
  if (v.level === "near") return `<span class="eta near">${esc(L10n.near)}</span>`;
  const at = new Date(new Date(v.fire.last_seen).getTime() + v.eta_hours * 3600e3).toISOString();
  const unit = state.lang === "en" ? L10n.h : ` ${L10n.h}`;
  return `<span class="eta ${v.level}">+${v.eta_hours}${unit}<small>${esc(L10n.by(clock(at)))}</small></span>`;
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
  document.querySelectorAll("#list-view [data-fire]").forEach((el) => el.addEventListener("click", () => {
    const v = el.dataset.i != null ? threats[Number(el.dataset.i)] : null;
    openFire(el.dataset.fire, v);
  }));
}

function renderDetail(fire) {
  const L10n = t();
  const marks = (state.snap.horizons || [1, 3, 6, 12]).map((h) => fire.steps[h - 1]).filter(Boolean);
  const hours = marks.map((s) => `<div class="hour h${s.hour}">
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
      ${fire.curing != null ? `<div class="wide"><dt>${esc(L10n.facts.curing)}</dt><dd>${esc(curingText(fire))}</dd></div>` : ""}
    </dl>
    ${fire.industrial ? "" : `<h3 class="section-title">${esc(L10n.threatsHere)}</h3>
    <ol class="villages">${threats.length ? threats.map((v) => `<li><div class="village">${etaCell({ ...v, fire })}
      <span><span class="name">${esc(placeName(v))}</span></span><span class="km">${esc(L10n.km(num(v.distance_km)))}</span></div></li>`).join("") : `<li class="empty">${esc(L10n.noThreats)}</li>`}</ol>
    <p class="model-note">${esc(L10n.model)}</p>`}
  </div>`;
  $("#back").addEventListener("click", closeFire);
}

function curingText(fire) {
  const L10n = t(), v = num(fire.curing, 0);
  if (fire.curing_source === "satellite") return L10n.curingSat(v, dayOnly(fire.curing_image));
  return fire.curing_source === "fixed" ? L10n.curingFixed(v) : L10n.curingCal(v);
}

function dayOnly(isoDate) {
  const d = new Date(`${isoDate}T12:00:00Z`);
  if (state.lang === "kk") return `${d.getUTCDate()} ${KK_MONTHS[d.getUTCMonth()]}`;
  return new Intl.DateTimeFormat(LOCALES[state.lang], { day: "numeric", month: "long", timeZone: "UTC" }).format(d);
}

function openFire(id, village) {
  if (state.source === "replay") return;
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

/* ---------- replay of the 2023 fire ---------- */
function replayFrames() {
  const d = state.replay.data;
  return d ? d.variants[state.replay.variant].frames : [];
}

function showReplayFrame() {
  const frames = replayFrames();
  if (!frames.length) return;
  const rp = state.replay;
  rp.idx = Math.max(0, Math.min(rp.idx, frames.length - 1));
  const frame = frames[rp.idx];
  state.snap = {
    source: "replay", generated_at: frame.at, horizons: [1, 3, 6, 12],
    fires: frame.fires.map((f) => ({ ...f, hotspots: [], industrial: false, region: null })),
  };
  const now = Math.floor(new Date(frame.at).getTime() / 60000);
  burnLayer.clearLayers();
  for (const [lat, lon, minute] of rp.data.hotspots) {
    if (minute > now) continue;
    const age = now - minute;
    const fresh = age <= 12 * 60;
    L.circleMarker([lat, lon], {
      radius: fresh ? 3 : 2, stroke: false, interactive: false,
      fillColor: fresh ? "#b3161b" : "#3b2a22", fillOpacity: fresh ? 0.9 : 0.55,
    }).addTo(burnLayer);
  }
  drawFires();
  const L10n = t().rp;
  const inZones = new Set(frame.fires.flatMap((f) => f.threats.map((v) => v.id))).size;
  $("#tl-time").textContent = dayClock(frame.at);
  $("#tl-pass").textContent = `${L10n.pass(rp.idx + 1, frames.length)}. ${L10n.inZones(inZones)}`;
  const slider = $("#tl-slider");
  slider.max = String(frames.length - 1);
  slider.value = String(rp.idx);
}

function renderReplayPanel() {
  const d = state.replay.data, L10n = t(), R = L10n.rp;
  const score = d.variants[state.replay.variant].score;
  const lead = score.median_lead_hours;
  const fuelLabel = (e) => ({ calendar: R.fuelMonth, satellite: R.fuelSat, dry: R.fuelCured })[e.fuel];
  $("#replay-view").innerHTML = `
    <h2 class="rp-title">${esc(d.event.title[state.lang])}</h2>
    <p class="rp-facts">${esc(R.facts)}</p>
    <p class="rp-fuel-label">${esc(R.fuelLabel)}</p>
    <div class="seg rp-fuel" role="group" aria-label="${esc(R.fuelLabel)}">
      ${["calendar", "satellite", "dry"].map((k) => `<button data-variant="${k}" aria-pressed="${state.replay.variant === k}">${esc(R["fuel" + k[0].toUpperCase() + k.slice(1)])}</button>`).join("")}
    </div>
    <div class="rp-score">
      <p class="lead num">${esc(R.lead(score.warned, score.reached))}</p>
      <p class="sub">${esc(R.leadSub(score.reached))}</p>
      <p class="sub">${esc(lead != null ? R.median(num(lead), num(Math.max(0, lead - score.firms_delay_hours))) : R.noLead)}</p>
      <p class="sub">${esc(R.unseen(score.unseen))} ${esc(R.falseAlarms(score.false_alarm))}</p>
    </div>
    <h3 class="section-title">${esc(R.outcomes)}</h3>
    <ol class="villages">${score.villages.filter((v) => v.outcome !== "false_alarm").map((v) => `<li><button class="village" data-reached="${esc(v.reached_at)}" data-lat="${v.lat}" data-lon="${v.lon}">
      <span class="eta ${v.outcome}">${esc(v.outcome === "warned" ? R.outcome.warned(num(v.lead_hours)) : R.outcome[v.outcome])}</span>
      <span><span class="name">${esc(placeName(v))}</span><br><span class="where">${esc(R.reachedAt(dayClock(v.reached_at)))}</span></span>
      <span></span></button></li>`).join("")}</ol>
    <h3 class="section-title">${esc(R.experiments)}</h3>
    <table class="rp-table">
      <thead><tr><th>${esc(R.colHorizon)}</th><th>${esc(R.colFuel)}</th><th>${esc(R.colWarned)}</th><th>${esc(R.colFalse)}</th></tr></thead>
      <tbody>${d.experiments.map((e) => `<tr class="${e.key === state.replay.variant ? "on" : ""}">
        <td>${esc(e.horizons.join(" / "))} ${esc(L10n.h)}</td><td>${esc(fuelLabel(e))}</td>
        <td class="num">${e.warned} / ${e.reached}</td><td class="num">${e.false_alarm}</td></tr>`).join("")}</tbody>
    </table>
    <p class="model-note">${esc(L10n.model)}</p>`;
  $("#replay-view").querySelectorAll("[data-variant]").forEach((b) => b.addEventListener("click", () => {
    state.replay.variant = b.dataset.variant;
    renderReplayPanel();
    showReplayFrame();
  }));
  $("#replay-view").querySelectorAll("[data-reached]").forEach((b) => b.addEventListener("click", () => {
    const frames = replayFrames();
    const target = new Date(b.dataset.reached).getTime();
    let i = frames.findIndex((f) => new Date(f.at).getTime() >= target);
    if (i < 0) i = frames.length - 1;
    state.replay.idx = Math.max(0, i - 1); // the pass just before the fire arrived
    stopReplay();
    showReplayFrame();
    map.flyTo([Number(b.dataset.lat), Number(b.dataset.lon)], 10, { duration: 0.8 });
  }));
}

function stopReplay() {
  clearInterval(state.replay.timer);
  state.replay.timer = null;
  $("#tl-play").textContent = t().rp.play;
}

function toggleReplay() {
  if (state.replay.timer) return stopReplay();
  if (state.replay.idx >= replayFrames().length - 1) state.replay.idx = 0;
  $("#tl-play").textContent = t().rp.pause;
  state.replay.timer = setInterval(() => {
    if (state.replay.idx >= replayFrames().length - 1) return stopReplay();
    state.replay.idx += 1;
    showReplayFrame();
  }, 900);
}

async function loadReplay() {
  const R = t().rp;
  try {
    if (!state.replay.data) {
      const r = await fetch("/api/replay");
      if (r.status === 503) {
        $("#replay-view").innerHTML = `<p class="sub">${esc(R.computing)}</p>`;
        setTimeout(() => { if (state.source === "replay") loadReplay(); }, 20e3);
        return;
      }
      if (!r.ok) throw new Error(r.status);
      state.replay.data = await r.json();
      state.replay.variant = state.replay.data.default_variant || "satellite";
      const first = state.replay.data.variants[state.replay.variant].frames.findIndex((f) => f.at >= "2023-06-08T08:00");
      state.replay.idx = Math.max(0, first);
    }
    if (state.source !== "replay") return;
    // open on the main fire, Semey Ormany between Semey and Borodulikha
    map.fitBounds([[50.3, 80.25], [50.95, 81.45]]);
    renderReplayPanel();
    showReplayFrame();
  } catch {
    $("#replay-view").innerHTML = `<p class="sub">${esc(t().failed)}</p>`;
  }
}

/* ---------- shared ---------- */
function applyStatic() {
  const L10n = t();
  document.documentElement.lang = state.lang;
  document.title = L10n.title;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = L10n[el.dataset.i18n]; });
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
  document.querySelectorAll("[data-source]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.source === state.source)));
  const replay = state.source === "replay";
  $("#replay-view").hidden = !replay;
  $("#timeline").hidden = !replay;
  $("#mine").hidden = replay;
  if (replay) {
    $("#summary").hidden = true;
    $("#list-view").hidden = true;
    $("#detail-view").hidden = true;
    $("#tl-play").textContent = state.replay.timer ? L10n.rp.pause : L10n.rp.play;
  }
  const banner = $("#banner");
  const text = state.source === "demo" ? L10n.demoBanner : replay ? L10n.rp.banner : "";
  banner.hidden = !text;
  banner.textContent = text;
}

function render() {
  applyStatic();
  if (state.source === "replay") {
    $("#updated").textContent = "";
    if (state.replay.data) { renderReplayPanel(); showReplayFrame(); }
    return;
  }
  const s = state.snap;
  if (!s) return;
  $("#updated").textContent = t().updated(dayClock(s.generated_at));
  renderSummary();
  renderList();
  const sel = state.selected && s.fires.find((f) => f.id === state.selected);
  if (sel) renderDetail(sel); else closeFire();
  drawFires();
}

async function load() {
  if (state.source === "replay") return loadReplay();
  const L10n = t();
  const source = state.source;
  try {
    const r = await fetch(`/api/snapshot?source=${source}`);
    if (state.source !== source) return;
    if (r.status === 503) {
      $("#summary").innerHTML = `<p class="sub">${esc(L10n.warming)}</p>`;
      setTimeout(load, 60e3);
      return;
    }
    if (!r.ok) throw new Error(r.status);
    state.snap = await r.json();
    if (state.selected && !state.snap.fires.some((f) => f.id === state.selected)) state.selected = null;
    const wanted = state.opened ? null : params.get("fire");
    render();
    if (wanted) { state.opened = true; openFire(wanted); }
  } catch {
    $("#summary").innerHTML = `<p class="sub">${esc(L10n.failed)}</p>`;
    setTimeout(load, 60e3);
  }
}

function setSource(source) {
  if (state.replay.timer) stopReplay();
  state.source = source;
  state.selected = null;
  state.snap = null;
  burnLayer.clearLayers();
  fireLayer.clearLayers();
  const url = new URL(location.href);
  if (source === "live") url.searchParams.delete("source"); else url.searchParams.set("source", source);
  url.searchParams.delete("fire");
  history.replaceState(null, "", url);
  applyStatic();
  if (source !== "replay") {
    map.fitBounds(KZ);
    $("#summary").hidden = false;
    $("#list-view").hidden = false;
    $("#summary").innerHTML = `<p class="sub">${esc(t().loading)}</p>`;
  }
  load();
}

/* ---------- my location and the bot link ---------- */
let meMarker = null;
function checkMe() {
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
      const r = await fetch(`/api/check?lat=${lat.toFixed(4)}&lon=${lon.toFixed(4)}&source=${state.source === "demo" ? "demo" : "live"}`);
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

fetch("/api/config").then((r) => r.json()).then((c) => {
  if (!c.telegram_bot) return;
  const a = $("#tg-link");
  a.href = `https://t.me/${encodeURIComponent(c.telegram_bot)}`;
  a.hidden = false;
}).catch(() => {});

/* ---------- wiring, once ---------- */
$("#check-me").addEventListener("click", checkMe);
document.querySelectorAll("[data-source]").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.source)));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
  state.lang = b.dataset.lang;
  writePref("sfr-lang", state.lang);
  render();
}));
$("#grab").addEventListener("click", () => $("#panel").classList.toggle("open"));
$("#tl-play").addEventListener("click", toggleReplay);
$("#tl-slider").addEventListener("input", (e) => {
  stopReplay();
  state.replay.idx = Number(e.target.value);
  showReplayFrame();
});
L.DomEvent.disableClickPropagation($("#timeline"));
L.DomEvent.disableScrollPropagation($("#timeline"));

applyStatic();
if (state.source !== "replay") $("#summary").innerHTML = `<p class="sub">${esc(t().loading)}</p>`;
load();
setInterval(() => { if (state.source === "live") load(); }, 5 * 60e3);
