import * as maplibregl from "https://cdn.jsdelivr.net/npm/maplibre-gl@6.20.0/dist/maplibre-gl.mjs";

const TZ = "Asia/Almaty"; // Kazakhstan uses one time zone, UTC+5, since March 2024
const LOCALES = { kk: "kk-KZ", ru: "ru-RU", en: "en-GB" };
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- words ---------- */
const T = {
  ru: {
    title: "Радар степных пожаров", skip: "К списку сёл", fire: "огонь", live: "Сейчас", demo: "Демо", replay: "2023",
    atRisk: "Сёла под угрозой", fires: "Пожары",
    checkMe: "Проверить моё место", tgAlerts: "Оповещения в Telegram", locating: "Определяю место…",
    noGeo: "Браузер не дал геопозицию. Разрешите доступ к местоположению или напишите село боту в Telegram.",
    mineSafe: "В 50 км от вас пожаров нет.",
    mineEta: (at, d) => `Огонь может дойти до вас к ${at}. Пожар в ${d} км.`,
    mineNear: (d) => `Пожар в ${d} км от вас. Прогноз на 12 часов сюда не доходит.`,
    mineFar: (d) => `Ближайший пожар в ${d} км, прогноз сюда не доходит.`,
    disclaimer: "Оценка по спутникам и модели, не замена МЧС. Видите огонь, звоните 112.", sources: "Данные:",
    updatedAt: (t) => `Данные спутников на ${t}.`, inHours: (h) => `через ${h} ч`,
    fireLine: (n, ago) => `${n}, последний снимок ${ago}.`, satShort: "по снимку MODIS",
    loading: "Загружаю спутниковые данные…",
    warming: "Первая загрузка со спутников ещё идёт. Обновлю страницу сама через минуту.",
    failed: "Сервер не ответил. Проверьте соединение, страница попробует снова через минуту.",
    demoBanner: "Демо: настоящие сёла, а пожары и погода выдуманы. Так радар выглядит в жаркий ветреный августовский день.",
    bigUnit: (n) => `${plural(n, "село", "села", "сёл")} ${n % 10 === 1 && n % 100 !== 11 ? "может" : "могут"} оказаться в зоне огня в ближайшие 12 часов.`,
    subRisk: (f) => `Активных пожаров: ${f}.`,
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
    howTitle: "Как считается прогноз",
    model: "Для каждой клетки карты размером около 440 на 290 м известно, что на ней растёт (ESA WorldCover 2021). Степь, кустарник, пашня и камыш горят по модели пастбищ CSIRO (Cheney и др., 1998), лес по канадской модели FBP C-3 или по траве под деревьями, если так выходит быстрее. Вода, города и снег огонь не пропускают. Время прихода огня в каждую клетку считается с ветром, температурой и влажностью каждого часа. Зоны строятся на 1, 3, 6 и 12 часов от последнего снимка, потому что следующий пролёт спутника бывает через 11 часов.",
    facts_cover: "Что горит по пути", cover: { forest: "лес", shrub: "кустарник", grass: "степь", crop: "пашня", built: "застройка", sparse: "редкая трава", snow: "снег", water: "вода", wetland: "камыш", moss: "мох", unknown: "нет данных" },
    industrialNote: "Эта точка горячая несколько дней подряд. Скорее всего, это факел или завод, а не пожар, поэтому прогноз не строится.",
    wind: (v) => `ветер ${v}`, temp: (t) => `${t}°`, rh: (r) => `влажн. ${r}%`,
    rp: {
      banner: "Повтор: настоящие снимки спутников и погода тех дней. Радар видит только то, что было известно на момент каждого пролёта.",
      facts: "Начался 8 июня 2023 в резервате «Семей орманы». Сгорело 63 333 га, погибли 14 человек.",
      fuelLabel: "Сухость травы", fuelCalendar: "По календарю", fuelSatellite: "По спутнику", fuelDry: "Полностью сухая",
      leadSub: "сёл, до которых дошёл огонь, радар предупредил бы заранее",
      median: (h, adj) => `Упреждение ${h} ч от пролёта спутника, около ${adj} ч с учётом задержки FIRMS.`,
      noLead: "Ни одно село не попало в зону прогноза раньше, чем до него дошёл огонь.",
      unseen: (n) => `${n} ${plural(n, "село", "села", "сёл")} спутник впервые увидел уже горящими.`,
      falseAlarms: (n) => `Ложных тревог: ${n}.`,
      experiments: "Что меняли", colHorizon: "Зоны", colFuel: "Трава", colWarned: "Заранее", colFalse: "Ложные", colModel: "Модель", modelEllipse: "эллипс", modelCover: "по карте", modelBreaks: "карта и дороги",
      fuelMonth: "календарь", fuelSat: "спутник", fuelCured: "сухая",
      outcomes: "Сёла, до которых дошёл огонь",
      outcome: { warned: (h) => `за ${h} ч`, missed: "пропуск", unseen: "сразу" },
      reachedAt: (t) => `огонь у села ${t}`,
      pass: (i, n) => `пролёт ${i} из ${n}`, inZones: (n) => `в зонах ${n} ${plural(n, "село", "села", "сёл")}`,
      computing: "Повтор ещё считается на сервере, около минуты. Обновлю сама.",
      play: "Воспроизвести", pause: "Пауза",
    },
  },
  kk: {
    title: "Дала өрті радары", skip: "Ауылдар тізіміне", fire: "өрт", live: "Қазір", demo: "Демо", replay: "2023",
    atRisk: "Қауіп төнген ауылдар", fires: "Өрттер",
    checkMe: "Менің орнымды тексеру", tgAlerts: "Telegram-дағы ескертулер", locating: "Орныңызды анықтап жатырмын…",
    noGeo: "Браузер геолокацияны бермеді. Орынға рұқсат беріңіз немесе ауылдың атын Telegram-ботқа жазыңыз.",
    mineSafe: "Сізден 50 км ішінде өрт жоқ.",
    mineEta: (at, d) => `Өрт сізге ${at} дейін жетуі мүмкін. Өрт ${d} км жерде.`,
    mineNear: (d) => `Өрт сізден ${d} км жерде. 12 сағаттық болжам мұнда жетпейді.`,
    mineFar: (d) => `Ең жақын өрт ${d} км жерде, болжам мұнда жетпейді.`,
    disclaimer: "Спутник пен модель бойынша бағалау, ТЖМ-ді алмастырмайды. Өрт көрсеңіз, 112-ге қоңырау шалыңыз.", sources: "Деректер:",
    updatedAt: (t) => `Спутник деректері ${t} кезіне.`, inHours: (h) => `${h} сағаттан кейін`,
    fireLine: (n, ago) => `${n}, соңғы сурет ${ago}.`, satShort: "MODIS суреті бойынша",
    loading: "Спутник деректері жүктелуде…",
    warming: "Спутниктен алғашқы жүктеу әлі жүріп жатыр. Бет бір минуттан кейін өзі жаңарады.",
    failed: "Сервер жауап бермеді. Байланысты тексеріңіз, бет бір минуттан кейін қайта тырысады.",
    demoBanner: "Демо: ауылдар шын, ал өрт пен ауа райы ойдан алынған. Радар ыстық әрі желді тамыз күнінде осылай көрінеді.",
    bigUnit: () => "ауыл алдағы 12 сағатта өрт аймағына түсуі мүмкін.",
    subRisk: (f) => `Белсенді өрттер: ${f}.`,
    leadCalm: "Ауылдарға қауіп жоқ",
    subCalm: (f) => `Белсенді өрттер: ${f}. 12 сағаттық болжам ауылдарға жетпейді.`,
    subSnow: (f) => `Суреттердегі ошақтар: ${f}. Жер қар астында, өрт далаға таралмайды.`,
    leadNone: "Белсенді өрт жоқ",
    subNone: "NOAA-20 және NOAA-21 спутниктері соңғы тәулікте Қазақстанда ошақ көрмейді.",
    showDemo: "Демоны көрсету", showReplay: "2023 жылғы өрт", noVillages: "Болжам аймағына бірде-бір ауыл түспейді.",
    near: "жақын", by: (t) => `${t} дейін`, km: (d) => `${d} км`, h: "сағ",
    hotspots: (n) => `${n} ошақ`,
    ago: (h) => (h < 1 ? "бір сағаттан аз бұрын" : `${Math.round(h)} сағ бұрын`),
    industrial: "Өнеркәсіптік жылу көзі", outside: "Шекарадан тыс", back: "Барлық өрттер",
    spread: (v) => `${v} км/сағ`, stopped: { snow: "өрт тоқтаған: қар", fuel: "өрт тоқтаған" },
    facts: { seen: "Соңғы сурет", first: "Алғашқы ошақ", frp: "Өрт қуаты", area: "Ошақтар ауданы", curing: "Шөптің құрғақтығы" },
    curingSat: (v, d) => `${v}%, MODIS суреті бойынша (${d})`, curingCal: (v) => `${v}%, күнтізбе бойынша`, curingFixed: (v) => `${v}%, берілген`,
    threatsHere: "Осы өрттің маңындағы ауылдар", noThreats: "Бұл өрттің маңында ауыл жоқ.",
    howTitle: "Болжам қалай есептеледі",
    model: "Картаның шамамен 440 × 290 м әр торында не өсетіні белгілі (ESA WorldCover 2021). Дала, бұта, егістік пен қамыс CSIRO жайылым моделі бойынша жанады (Cheney және т.б., 1998), орман канадалық FBP C-3 моделі бойынша немесе ағаш астындағы шөп бойынша, қайсысы жылдам болса. Су, қала мен қар өртті өткізбейді. Өрттің әр торға жету уақыты әр сағаттың желі, температурасы мен ылғалдылығымен есептеледі. Аймақтар соңғы суреттен 1, 3, 6 және 12 сағатқа салынады, өйткені спутник келесі рет 11 сағаттан кейін өтуі мүмкін.",
    facts_cover: "Өрт жолында не бар", cover: { forest: "орман", shrub: "бұта", grass: "дала", crop: "егістік", built: "құрылыс", sparse: "сирек шөп", snow: "қар", water: "су", wetland: "қамыс", moss: "мүк", unknown: "дерек жоқ" },
    industrialNote: "Бұл нүкте бірнеше күн қатарынан ыстық. Бұл өрт емес, алау немесе зауыт болуы ықтимал, сондықтан болжам жасалмайды.",
    wind: (v) => `жел ${v}`, temp: (t) => `${t}°`, rh: (r) => `ылғ. ${r}%`,
    rp: {
      banner: "Қайталау: спутниктің шын суреттері және сол күндердің ауа райы. Радар әр өту сәтінде белгілі болған деректерді ғана көреді.",
      facts: "2023 жылғы 8 маусымда «Семей орманы» резерватында басталды. 63 333 га өртеніп, 14 адам қаза тапты.",
      fuelLabel: "Шөптің құрғақтығы", fuelCalendar: "Күнтізбе", fuelSatellite: "Спутник", fuelDry: "Толық құрғақ",
      leadSub: "өрт жеткен ауылдардың қаншасына радар алдын ала ескертер еді",
      median: (h, adj) => `Алдын ала ескерту спутник өткеннен ${h} сағ, FIRMS кідірісін ескерсек шамамен ${adj} сағ.`,
      noLead: "Өрт жеткенге дейін бірде-бір ауыл болжам аймағына түспеді.",
      unseen: (n) => `${n} ауылды спутник алғаш рет жанып жатқанда көрді.`,
      falseAlarms: (n) => `Жалған дабылдар: ${n}.`,
      experiments: "Не өзгерттік", colHorizon: "Аймақтар", colFuel: "Шөп", colWarned: "Алдын ала", colFalse: "Жалған", colModel: "Модель", modelEllipse: "эллипс", modelCover: "карта бойынша", modelBreaks: "карта мен жолдар",
      fuelMonth: "күнтізбе", fuelSat: "спутник", fuelCured: "құрғақ",
      outcomes: "Өрт жеткен ауылдар",
      outcome: { warned: (h) => `${h} сағ бұрын`, missed: "өткізілді", unseen: "бірден" },
      reachedAt: (t) => `өрт ауылда ${t}`,
      pass: (i, n) => `${n} өтудің ${i}-сі`, inZones: (n) => `аймақтарда ${n} ауыл`,
      computing: "Қайталау серверде әлі есептелуде, шамамен бір минут. Өзім жаңартамын.",
      play: "Ойнату", pause: "Кідірту",
    },
  },
  en: {
    title: "Steppe Fire Radar", skip: "Skip to villages", fire: "fire", live: "Now", demo: "Demo", replay: "2023",
    atRisk: "Villages at risk", fires: "Fires",
    checkMe: "Check my location", tgAlerts: "Alerts in Telegram", locating: "Finding your location…",
    noGeo: "The browser did not share a location. Allow location access, or send your village name to the Telegram bot.",
    mineSafe: "No fires within 50 km of you.",
    mineEta: (at, d) => `Fire may reach you by ${at}. It is ${d} km away.`,
    mineNear: (d) => `Fire ${d} km from you. The 12-hour forecast does not reach you.`,
    mineFar: (d) => `The nearest fire is ${d} km away; the forecast does not reach you.`,
    disclaimer: "An estimate from satellites and a model, not a replacement for emergency services. If you see fire, call 112.", sources: "Data:",
    updatedAt: (t) => `Satellite data as of ${t}.`, inHours: (h) => `in ${h} h`,
    fireLine: (n, ago) => `${n}, latest image ${ago}.`, satShort: "from MODIS",
    loading: "Loading satellite data…",
    warming: "The first satellite download is still running. The page will refresh itself in a minute.",
    failed: "The server did not answer. Check your connection; the page will retry in a minute.",
    demoBanner: "Demo: the villages are real, the fires and weather are made up. This is the radar on a hot, windy August afternoon.",
    bigUnit: (n) => `${n === 1 ? "village" : "villages"} could be in the fire's path within 12 hours.`,
    subRisk: (f) => `Active fires: ${f}.`,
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
    howTitle: "How the forecast works",
    model: "Every map cell, about 440 by 290 m, knows what grows on it (ESA WorldCover 2021). Steppe, shrubs, cropland and reeds burn by the CSIRO grassland model (Cheney et al., 1998), forest by the Canadian FBP C-3 model or by the grass under the trees, whichever is faster. Water, towns and snow stop the fire. The arrival time of the fire in every cell uses each hour's wind, temperature and humidity. Zones are drawn for 1, 3, 6 and 12 hours after the latest image, because the next satellite pass can be 11 hours away.",
    facts_cover: "What burns on the way", cover: { forest: "forest", shrub: "shrubs", grass: "steppe", crop: "cropland", built: "built-up", sparse: "sparse grass", snow: "snow", water: "water", wetland: "reeds", moss: "moss", unknown: "no data" },
    industrialNote: "This spot has been hot for several days in a row. It is most likely a gas flare or a plant, not a wildfire, so no forecast is made.",
    wind: (v) => `wind ${v}`, temp: (t) => `${t}°`, rh: (r) => `RH ${r}%`,
    rp: {
      banner: "Replay: real satellite images and the weather of those days. At each pass the radar sees only what was known at that moment.",
      facts: "Started on 8 June 2023 in the Semey Ormany reserve. 63,333 ha burned and 14 people died.",
      fuelLabel: "Grass dryness", fuelCalendar: "By month", fuelSatellite: "By satellite", fuelDry: "Fully dry",
      leadSub: "villages the fire reached would have been warned in advance",
      median: (h, adj) => `Lead time ${h} h from the satellite pass, about ${adj} h after the FIRMS delay.`,
      noLead: "No village was inside a forecast zone before the fire reached it.",
      unseen: (n) => `${n} ${n === 1 ? "village was" : "villages were"} first seen by the satellite already burning.`,
      falseAlarms: (n) => `False alarms: ${n}.`,
      experiments: "What we changed", colHorizon: "Zones", colFuel: "Grass", colWarned: "Warned", colFalse: "False", colModel: "Model", modelEllipse: "ellipse", modelCover: "land cover", modelBreaks: "land cover and roads",
      fuelMonth: "calendar", fuelSat: "satellite", fuelCured: "dry",
      outcomes: "Villages the fire reached",
      outcome: { warned: (h) => `${h} h ahead`, missed: "missed", unseen: "at once" },
      reachedAt: (t) => `fire at the village ${t}`,
      pass: (i, n) => `pass ${i} of ${n}`, inZones: (n) => `${n} ${n === 1 ? "village" : "villages"} in zones`,
      computing: "The replay is still being computed on the server, about a minute. I will refresh by myself.",
      play: "Play", pause: "Pause",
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

const COLORS = { 1: "#ff4a2b", 3: "#ff8a1d", 6: "#ffc23d", 12: "#d9c98f" };
const LEVEL_HOUR = { critical: 1, high: 3, watch: 6, later: 12 };
const RANK = { critical: 0, high: 1, watch: 2, later: 3, near: 4 };
const SOURCES = ["live", "demo", "replay"];
const KZ = [[46.5, 40.6], [87.3, 55.4]]; // [west, south], [east, north]

const params = new URLSearchParams(location.search);
const state = {
  lang: ["kk", "ru", "en"].includes(params.get("lang")) ? params.get("lang") : readPref("sfr-lang", "ru"),
  source: SOURCES.includes(params.get("source")) ? params.get("source") : "live",
  snap: null,
  selected: null,
  opened: false,
  arrived: false,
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
function dayOnly(isoDate) {
  const d = new Date(`${isoDate}T12:00:00Z`);
  if (state.lang === "kk") return `${d.getUTCDate()} ${KK_MONTHS[d.getUTCMonth()]}`;
  return new Intl.DateTimeFormat(LOCALES[state.lang], { day: "numeric", month: "long", timeZone: "UTC" }).format(d);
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
function arrow(bearing) {
  return `<svg class="arrow" viewBox="0 0 24 24" style="transform: rotate(${Math.round(bearing)}deg)" aria-hidden="true"><path d="M12 20V4M6 10l6-6 6 6"/></svg>`;
}
function isPhone() { return matchMedia("(max-width: 760px)").matches; }

/* ---------- map ---------- */
function labelField(lang) {
  if (lang === "en") return ["coalesce", ["get", "name:en"], ["get", "name_en"], ["get", "name:latin"], ["get", "name"]];
  return ["coalesce", ["get", `name:${lang}`], ["get", lang === "kk" ? "name:ru" : "name:kk"], ["get", "name"]];
}

function baseStyle(lang) {
  const place = (id, cls, minzoom, size, color) => ({
    id, type: "symbol", source: "omt", "source-layer": "place", minzoom,
    filter: ["match", ["get", "class"], cls, true, false],
    layout: { "text-field": labelField(lang), "text-font": ["Noto Sans Regular"], "text-size": size, "text-max-width": 8 },
    paint: { "text-color": color, "text-halo-color": "#0d110e", "text-halo-width": 1.4 },
  });
  return {
    version: 8,
    projection: { type: "globe" },
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    sources: {
      omt: { type: "vector", url: "https://tiles.openfreemap.org/planet" },
    },
    sky: { "atmosphere-blend": ["interpolate", ["linear"], ["zoom"], 0, 0.8, 5, 0.3, 7, 0] },
    layers: [
      { id: "bg", type: "background", paint: { "background-color": "#151a14" } },
      { id: "water", type: "fill", source: "omt", "source-layer": "water", paint: { "fill-color": "#0b1a1f", "fill-opacity": 0.92 } },
      { id: "rivers", type: "line", source: "omt", "source-layer": "waterway", minzoom: 6, paint: { "line-color": "#123039", "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.6, 12, 2] } },
      { id: "roads", type: "line", source: "omt", "source-layer": "transportation", minzoom: 7,
        filter: ["match", ["get", "class"], ["motorway", "trunk", "primary"], true, false],
        paint: { "line-color": "#262b25", "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.5, 12, 1.6] } },
      { id: "countries", type: "line", source: "omt", "source-layer": "boundary", filter: ["==", ["get", "admin_level"], 2],
        paint: { "line-color": "rgba(239,232,220,0.16)", "line-width": 0.8 } },
      place("village", ["village"], 10, 11, "#8b867b"),
      place("town", ["town"], 7, 12, "#a39d90"),
      place("city", ["city"], 3, ["interpolate", ["linear"], ["zoom"], 3, 10.5, 9, 15], "#c9c2b4"),
    ],
  };
}

const map = new maplibregl.Map({
  container: "map",
  style: baseStyle(state.lang),
  center: [67.5, 47.5],
  zoom: 1.6,
  attributionControl: { compact: true },
  maxPitch: 60,
});
window.__radarMap = map; // handy in devtools
map.addControl(new maplibregl.NavigationControl({ showCompass: true, visualizePitch: true }), "top-right");

const EMPTY = { type: "FeatureCollection", features: [] };
let mapReady = false;
const coneMarkers = [];
let meMarker = null;

function panelPadding() {
  const dock = state.source === "replay" ? 120 : 40;
  if (isPhone()) return { top: 40, left: 30, right: 30, bottom: Math.round(innerHeight * 0.5) + 30 };
  return { top: 40, left: 404 + 16 * 2 + 30, right: 80, bottom: dock };
}

map.once("style.load", () => {
  map.addSource("border", { type: "geojson", data: EMPTY });
  map.addSource("regions", { type: "geojson", data: EMPTY });
  map.addSource("cones", { type: "geojson", data: EMPTY });
  map.addSource("burn", { type: "geojson", data: EMPTY });
  map.addSource("hot", { type: "geojson", data: EMPTY });
  map.addSource("fires", { type: "geojson", data: EMPTY });
  map.addSource("villages", { type: "geojson", data: EMPTY });

  map.addLayer({ id: "regions", type: "line", source: "regions", paint: { "line-color": "rgba(239,232,220,0.1)", "line-width": 0.7 } });
  map.addLayer({ id: "border", type: "line", source: "border", paint: { "line-color": "rgba(239,232,220,0.45)", "line-width": 1.2, "line-dasharray": [3, 2] } });
  const coneColor = ["match", ["get", "hour"], 1, COLORS[1], 3, COLORS[3], 6, COLORS[6], COLORS[12]];
  map.addLayer({ id: "cones-fill", type: "fill", source: "cones",
    paint: { "fill-color": coneColor, "fill-opacity": ["case", ["get", "focus"], ["match", ["get", "hour"], 1, 0.26, 3, 0.18, 6, 0.13, 0.09], 0.04] } });
  map.addLayer({ id: "cones-line", type: "line", source: "cones",
    paint: { "line-color": coneColor, "line-width": ["case", ["get", "focus"], 1.4, 0.6], "line-opacity": ["case", ["get", "focus"], 0.95, 0.35] } });
  map.addLayer({ id: "burn", type: "circle", source: "burn",
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 1.2, 11, 4], "circle-color": ["case", ["get", "fresh"], "#ff6a2a", "#5a3020"],
      "circle-opacity": ["case", ["get", "fresh"], 0.9, 0.55], "circle-blur": 0.3 } });
  map.addLayer({ id: "hot-glow", type: "circle", source: "hot",
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, 5, 8, 9, 12, 16], "circle-color": ["case", ["get", "industrial"], "#7db6cf", "#ff6a1f"],
      "circle-blur": 0.7, "circle-opacity": 0.45 } });
  map.addLayer({ id: "hot-core", type: "circle", source: "hot", minzoom: 6,
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, 1.6, 8, 3, 12, 5], "circle-color": ["case", ["get", "industrial"], "#cfe9f5", "#ffe2b0"],
      "circle-stroke-color": ["case", ["get", "industrial"], "#7db6cf", "#ff4a2b"], "circle-stroke-width": 1 } });
  map.addLayer({ id: "fire-ring", type: "circle", source: "fires", maxzoom: 7.5,
    paint: { "circle-radius": ["case", ["get", "danger"], 15, 9], "circle-color": "rgba(0,0,0,0)", "circle-stroke-width": 2,
      "circle-stroke-color": ["match", ["get", "level"], "critical", COLORS[1], "high", COLORS[3], "watch", COLORS[6], "later", COLORS[12], "industrial", "#7db6cf", "rgba(239,232,220,0.5)"] } });
  map.addLayer({ id: "villages", type: "circle", source: "villages",
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 3.5, 10, 6.5], "circle-color": ["match", ["get", "level"], "critical", COLORS[1], "high", COLORS[3], "watch", COLORS[6], "later", COLORS[12], "#9c9478"],
      "circle-stroke-color": "#0d110e", "circle-stroke-width": 1.5 } });
  map.addLayer({ id: "village-names", type: "symbol", source: "villages", minzoom: 8.5,
    filter: ["!=", ["get", "level"], "near"],
    layout: { "text-field": ["get", "label"], "text-font": ["Noto Sans Regular"], "text-size": 12, "text-offset": [0.8, 0], "text-anchor": "left", "text-optional": true },
    paint: { "text-color": "#efe8dc", "text-halo-color": "#0d110e", "text-halo-width": 1.6 } });

  for (const id of ["hot-core", "hot-glow", "fire-ring", "cones-fill"]) {
    map.on("click", id, (e) => { const f = e.features?.[0]; if (f?.properties.fire) openFire(f.properties.fire); });
    map.on("mouseenter", id, () => { map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", id, () => { map.getCanvas().style.cursor = ""; });
  }

  fetch("/api/border").then((r) => r.json()).then((g) => map.getSource("border").setData(g)).catch(() => {});
  fetch("/api/regions").then((r) => r.json()).then((g) => map.getSource("regions").setData(g)).catch(() => {});
  mapReady = true;
  drawMap();
});
map.on("zoomend", () => drawConeLabels());

function arrive(bounds) {
  if (state.arrived) return;
  state.arrived = true;
  map.fitBounds(bounds || KZ, { padding: panelPadding(), duration: REDUCED ? 0 : 2600, curve: 1.3, essential: false });
}

function featureCollection(features) { return { type: "FeatureCollection", features }; }

function drawMap() {
  if (!mapReady) return;
  const snap = state.snap;
  const fires = snap?.fires || [];
  const cones = [], hot = [], points = [], villages = [];
  for (const fire of fires) {
    const focus = !state.selected || state.selected === fire.id;
    for (const cone of [...fire.cones].reverse()) {
      cones.push({ type: "Feature", properties: { fire: fire.id, hour: cone.hour, focus }, geometry: coneGeometry(cone) });
    }
    for (const h of fire.hotspots || []) {
      hot.push({ type: "Feature", properties: { fire: fire.id, industrial: !!fire.industrial }, geometry: { type: "Point", coordinates: [h.lon, h.lat] } });
    }
    const danger = LEVEL_HOUR[fire.level] != null;
    points.push({ type: "Feature", properties: { fire: fire.id, level: fire.industrial ? "industrial" : fire.level, danger }, geometry: { type: "Point", coordinates: [fire.lon, fire.lat] } });
    if (!focus) continue;
    for (const v of fire.threats) {
      villages.push({ type: "Feature", properties: { level: v.level, label: placeName(v) }, geometry: { type: "Point", coordinates: [v.lon, v.lat] } });
    }
  }
  map.getSource("cones").setData(featureCollection(cones));
  map.getSource("hot").setData(featureCollection(hot));
  map.getSource("fires").setData(featureCollection(points));
  map.getSource("villages").setData(featureCollection(villages));
  if (state.source !== "replay") map.getSource("burn").setData(EMPTY);
  drawConeLabels();
}

function coneGeometry(cone) {
  return cone.polygons?.length ? { type: "MultiPolygon", coordinates: cone.polygons } : { type: "Polygon", coordinates: [cone.ring] };
}

function coneOutline(cone) {
  return cone.polygons?.length ? cone.polygons.flatMap((p) => p[0]) : cone.ring;
}

function farthestPoint(ring, lat, lon) {
  let best = ring[0], bestD = -1;
  const k = Math.cos((lat * Math.PI) / 180);
  for (const [x, y] of ring) {
    const d = ((x - lon) * k) ** 2 + (y - lat) ** 2;
    if (d > bestD) { bestD = d; best = [x, y]; }
  }
  return best;
}

function drawConeLabels() {
  while (coneMarkers.length) coneMarkers.pop().remove();
  const snap = state.snap;
  if (!snap || !mapReady) return;
  const zoom = map.getZoom();
  if (zoom < 6.5) return;
  for (const fire of snap.fires) {
    if (fire.stopped_by || !fire.cones.length) continue;
    if (state.selected && state.selected !== fire.id) continue;
    if (state.source === "replay" && fire.hotspot_count < 10) continue;
    const outer = fire.cones.at(-1).hour;
    for (const cone of fire.cones) {
      if (zoom < 9.5 && !state.selected && cone.hour !== outer) continue;
      const el = document.createElement("div");
      el.className = `cone-label h${cone.hour}`;
      el.textContent = clock(cone.at);
      coneMarkers.push(new maplibregl.Marker({ element: el }).setLngLat(farthestPoint(coneOutline(cone), fire.lat, fire.lon)).addTo(map));
    }
  }
}

function flyToFire(fire, village) {
  if (!mapReady) return;
  if (village) return map.flyTo({ center: [village.lon, village.lat], zoom: 11, padding: panelPadding(), duration: REDUCED ? 0 : 1200 });
  const outer = fire.cones.at(-1);
  const pts = outer ? coneOutline(outer) : (fire.hotspots || []).map((h) => [h.lon, h.lat]);
  if (!pts.length) return map.flyTo({ center: [fire.lon, fire.lat], zoom: 10, padding: panelPadding() });
  const b = new maplibregl.LngLatBounds(pts[0], pts[0]);
  for (const p of pts) b.extend(p);
  map.fitBounds(b, { padding: panelPadding(), maxZoom: 11.5, duration: REDUCED ? 0 : 1200 });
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
    box.innerHTML = `<p class="big"><span class="n">${atRisk}</span> ${esc(L10n.bigUnit(atRisk))}</p><p class="sub">${esc(L10n.subRisk(fires.length))} ${esc(updatedLine())}</p>`;
  } else if (fires.length) {
    box.innerHTML = `<p class="calm">${esc(L10n.leadCalm)}</p><p class="sub">${esc(allStopped ? L10n.subSnow(fires.length) : L10n.subCalm(fires.length))} ${esc(updatedLine())}</p>`;
  } else {
    box.innerHTML = `<p class="calm">${esc(L10n.leadNone)}</p><p class="sub">${esc(L10n.subNone)} ${esc(updatedLine())}</p>
      ${state.source === "live" ? `<div class="actions"><button class="btn primary" data-go="replay">${esc(L10n.showReplay)}</button><button class="btn" data-go="demo">${esc(L10n.showDemo)}</button></div>` : ""}`;
    box.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.go)));
  }
}

function updatedLine() {
  return state.source === "live" && state.snap?.generated_at ? t().updatedAt(clock(state.snap.generated_at)) : "";
}

function etaCell(v, last) {
  const L10n = t();
  if (v.level === "near") return `<span class="eta near">${esc(L10n.near)}</span>`;
  const at = new Date(new Date(last).getTime() + v.eta_hours * 3600e3).toISOString();
  return `<span class="eta ${v.level}">${esc(L10n.by(clock(at)))}</span>`;
}

function renderList() {
  const L10n = t();
  const threats = allThreats();
  $("#villages").innerHTML = threats.length
    ? threats.map((v, i) => `<li><button class="row" data-fire="${esc(v.fire.id)}" data-i="${i}">
        ${etaCell(v, v.fire.last_seen)}
        <span><span class="name">${esc(placeName(v))}</span><br><span class="where">${esc(regionName(v.fire.region))}</span></span>
        <span class="km">${esc(L10n.km(num(v.distance_km)))}</span></button></li>`).join("")
    : `<li class="empty">${esc(L10n.noVillages)}</li>`;
  $("#fires").innerHTML = state.snap.fires.map((f) => {
    const step = f.steps[0];
    const right = f.industrial ? "" : f.stopped_by
      ? `<span class="wind">${esc(L10n.stopped[f.stopped_by])}</span>`
      : step ? `<span class="wind">${arrow(step.weather.wind_from_deg + 180)}${esc(L10n.spread(num(step.ros_kmh)))}</span>` : "";
    return `<li><button class="card" data-fire="${esc(f.id)}">
      <span class="dot ${esc(f.industrial ? "industrial" : f.level)}"></span>
      <span><span class="title">${esc(f.industrial ? L10n.industrial : regionName(f.region))}</span><br>
      <span class="meta">${esc(L10n.hotspots(f.hotspot_count))}, ${esc(L10n.ago(f.age_hours))}</span></span>
      ${right}</button></li>`;
  }).join("");
  document.querySelectorAll("#summary-view [data-fire]").forEach((el) => el.addEventListener("click", () => {
    const v = el.dataset.i != null ? threats[Number(el.dataset.i)] : null;
    openFire(el.dataset.fire, v);
  }));
}

function coverText(fire) {
  const mix = Object.entries(fire.cover_mix || {});
  if (!mix.length) return "";
  return mix.slice(0, 4).map(([k, v]) => `${t().cover[k] || k} ${v}%`).join(", ");
}

function curingText(fire) {
  const L10n = t(), v = num(fire.curing, 0);
  if (fire.curing_source === "satellite") return L10n.curingSat(v, dayOnly(fire.curing_image));
  return fire.curing_source === "fixed" ? L10n.curingFixed(v) : L10n.curingCal(v);
}

function renderDetail(fire) {
  const L10n = t();
  const marks = (state.snap.horizons || [1, 3, 6, 12]).map((h) => fire.steps[h - 1]).filter(Boolean);
  const hours = marks.map((s) => `<div class="hour h${s.hour}">
      <span class="at">${esc(clock(s.at))}<span class="in">${esc(L10n.inHours(s.hour))}</span></span>
      <span class="ros">${esc(L10n.fire)} ${esc(L10n.spread(num(s.ros_kmh)))}</span>
      <span class="wx">${arrow(s.weather.wind_from_deg + 180)}${esc(L10n.wind(Math.round(s.weather.wind_kmh)))}</span>
      <span class="wx">${esc(L10n.temp(Math.round(s.weather.temp_c)))}, ${esc(L10n.rh(s.weather.rh))}</span></div>`).join("");
  const threats = fire.threats.slice(0, 30);
  const line = L10n.fireLine(L10n.hotspots(fire.hotspot_count), L10n.ago(fire.age_hours)) + (fire.stopped_by ? ` ${L10n.stopped[fire.stopped_by]}.` : "");
  $("#detail-view").innerHTML = `
    <button class="back" id="back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>${esc(L10n.back)}</button>
    <h2 class="detail-title">${esc(fire.industrial ? L10n.industrial : regionName(fire.region))}</h2>
    <p class="meta">${esc(line)}</p>
    ${fire.industrial ? `<p class="note">${esc(L10n.industrialNote)}</p>` : `<div class="hours">${hours}</div>`}
    <dl class="facts">
      <div><dt>${esc(L10n.facts.seen)}</dt><dd>${esc(dayClock(fire.last_seen))}</dd></div>
      <div><dt>${esc(L10n.facts.first)}</dt><dd>${esc(dayClock(fire.first_seen))}</dd></div>
      <div><dt>${esc(L10n.facts.frp)}</dt><dd>${esc(num(fire.frp_mw, 0))} MW</dd></div>
      <div><dt>${esc(L10n.facts.area)}</dt><dd>${esc(num(fire.area_km2))} km²</dd></div>
      ${fire.curing != null ? `<div class="wide"><dt>${esc(L10n.facts.curing)}</dt><dd>${esc(curingText(fire))}</dd></div>` : ""}
      ${coverText(fire) ? `<div class="wide"><dt>${esc(L10n.facts_cover)}</dt><dd>${esc(coverText(fire))}</dd></div>` : ""}
    </dl>
    ${fire.industrial ? "" : `<h3 class="h">${esc(L10n.threatsHere)}</h3>
    <ol class="rows">${threats.length ? threats.map((v) => `<li><div class="row">${etaCell(v, fire.last_seen)}
      <span><span class="name">${esc(placeName(v))}</span></span><span class="km">${esc(L10n.km(num(v.distance_km)))}</span></div></li>`).join("") : `<li class="empty">${esc(L10n.noThreats)}</li>`}</ol>
    <details class="note"><summary>${esc(L10n.howTitle)}</summary><p>${esc(L10n.model)}</p></details>`}`;
  $("#back").addEventListener("click", closeFire);
}

function showView(id) {
  for (const v of ["summary-view", "detail-view", "replay-view"]) $(`#${v}`).hidden = v !== id;
  $("#panel-body").scrollTop = 0;
}

function openFire(id, village) {
  if (state.source === "replay") return;
  const fire = state.snap?.fires.find((f) => f.id === id);
  if (!fire) return;
  state.selected = id;
  const url = new URL(location.href);
  url.searchParams.set("fire", id);
  history.replaceState(null, "", url);
  renderDetail(fire);
  showView("detail-view");
  drawMap();
  flyToFire(fire, village);
}

function closeFire() {
  state.selected = null;
  const url = new URL(location.href);
  if (url.searchParams.has("fire")) { url.searchParams.delete("fire"); history.replaceState(null, "", url); }
  showView("summary-view");
  drawMap();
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
  if (mapReady) {
    const burn = [];
    for (const [lat, lon, minute] of rp.data.hotspots) {
      if (minute > now) continue;
      burn.push({ type: "Feature", properties: { fresh: now - minute <= 12 * 60 }, geometry: { type: "Point", coordinates: [lon, lat] } });
    }
    map.getSource("burn").setData(featureCollection(burn));
  }
  drawMap();
  const R = t().rp;
  const inZones = new Set(frame.fires.flatMap((f) => f.threats.map((v) => v.id))).size;
  $("#tl-time").textContent = dayClock(frame.at);
  $("#tl-pass").textContent = `${R.pass(rp.idx + 1, frames.length)}, ${R.inZones(inZones)}`;
  const slider = $("#tl-slider");
  slider.max = String(frames.length - 1);
  slider.value = String(rp.idx);
  slider.style.setProperty("--p", `${(rp.idx / Math.max(1, frames.length - 1)) * 100}%`);
}

function renderReplayPanel() {
  const d = state.replay.data, L10n = t(), R = L10n.rp;
  const score = d.variants[state.replay.variant].score;
  const lead = score.median_lead_hours;
  const fuelLabel = (e) => ({ calendar: R.fuelMonth, satellite: R.fuelSat, dry: R.fuelCured })[e.fuel];
  const fuels = { calendar: R.fuelCalendar, satellite: R.fuelSatellite, dry: R.fuelDry };
  $("#replay-view").innerHTML = `
    <h2 class="rp-title">${esc(d.event.title[state.lang])}</h2>
    <p class="rp-facts">${esc(R.facts)}</p>
    <h3 class="h">${esc(R.fuelLabel)}</h3>
    <div class="seg rp-fuel" role="group" aria-label="${esc(R.fuelLabel)}">
      ${Object.entries(fuels).map(([k, label]) => `<button data-variant="${k}" aria-pressed="${state.replay.variant === k}">${esc(label)}</button>`).join("")}
    </div>
    <div class="rp-score">
      <p class="big"><span class="n">${score.warned}</span> <span class="of">/ ${score.reached}</span></p>
      <p class="sub">${esc(R.leadSub)}</p>
      <p class="sub">${esc(lead != null ? R.median(num(lead), num(Math.max(0, lead - score.firms_delay_hours))) : R.noLead)}</p>
      <p class="sub">${esc(R.unseen(score.unseen))} ${esc(R.falseAlarms(score.false_alarm))}</p>
    </div>
    <h3 class="h">${esc(R.outcomes)}</h3>
    <ol class="rows outcomes">${score.villages.filter((v) => v.outcome !== "false_alarm").map((v) => `<li><button class="row" data-reached="${esc(v.reached_at)}" data-lat="${v.lat}" data-lon="${v.lon}">
      <span class="eta ${v.outcome}">${esc(v.outcome === "warned" ? R.outcome.warned(num(v.lead_hours)) : R.outcome[v.outcome])}</span>
      <span><span class="name">${esc(placeName(v))}</span><br><span class="where">${esc(R.reachedAt(dayClock(v.reached_at)))}</span></span>
      <span></span></button></li>`).join("")}</ol>
    <h3 class="h">${esc(R.experiments)}</h3>
    <table class="rp-table">
      <thead><tr><th>${esc(R.colModel)}</th><th>${esc(R.colHorizon)}</th><th>${esc(R.colFuel)}</th><th>${esc(R.colWarned)}</th><th>${esc(R.colFalse)}</th></tr></thead>
      <tbody>${d.experiments.map((e) => `<tr class="${e.key === state.replay.variant ? "on" : ""}">
        <td>${esc(e.model === "landcover" ? R.modelBreaks : e.model === "landcover-no-breaks" ? R.modelCover : R.modelEllipse)}</td><td>${esc(e.horizons.join("/"))} ${esc(L10n.h)}</td><td>${esc(fuelLabel(e))}</td>
        <td>${e.warned} / ${e.reached}</td><td>${e.false_alarm}</td></tr>`).join("")}</tbody>
    </table>
    <details class="note"><summary>${esc(L10n.howTitle)}</summary><p>${esc(L10n.model)}</p></details>`;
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
    if (mapReady) map.flyTo({ center: [Number(b.dataset.lon), Number(b.dataset.lat)], zoom: 10, padding: panelPadding(), duration: REDUCED ? 0 : 1200 });
  }));
}

function stopReplay() {
  clearInterval(state.replay.timer);
  state.replay.timer = null;
  const play = $("#tl-play");
  play.classList.remove("on");
  play.setAttribute("aria-label", t().rp.play);
}

function toggleReplay() {
  if (state.replay.timer) return stopReplay();
  if (state.replay.idx >= replayFrames().length - 1) state.replay.idx = 0;
  const play = $("#tl-play");
  play.classList.add("on");
  play.setAttribute("aria-label", t().rp.pause);
  state.replay.timer = setInterval(() => {
    if (state.replay.idx >= replayFrames().length - 1) return stopReplay();
    state.replay.idx += 1;
    showReplayFrame();
  }, 900);
}

async function loadReplay() {
  const R = t().rp;
  showView("replay-view");
  try {
    if (!state.replay.data) {
      $("#replay-view").innerHTML = `<p class="note">${esc(t().loading)}</p>`;
      const r = await fetch("/api/replay");
      if (r.status === 503) {
        $("#replay-view").innerHTML = `<p class="note">${esc(R.computing)}</p>`;
        setTimeout(() => { if (state.source === "replay") loadReplay(); }, 20e3);
        return;
      }
      if (!r.ok) throw new Error(r.status);
      state.replay.data = await r.json();
      state.replay.variant = state.replay.data.default_variant || "satellite";
      const first = replayFrames().findIndex((f) => f.at >= "2023-06-08T08:00");
      state.replay.idx = Math.max(0, first);
    }
    if (state.source !== "replay") return;
    renderReplayPanel();
    showReplayFrame();
    const bounds = [[80.25, 50.3], [81.45, 50.95]]; // Semey Ormany, between Semey and Borodulikha
    if (!state.arrived) arrive(bounds);
    else if (mapReady) map.fitBounds(bounds, { padding: panelPadding(), duration: REDUCED ? 0 : 1600 });
  } catch {
    $("#replay-view").innerHTML = `<p class="note">${esc(t().failed)}</p>`;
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
  $("#timeline").hidden = !replay;
  const banner = $("#banner");
  const text = state.source === "demo" ? L10n.demoBanner : replay ? L10n.rp.banner : "";
  banner.hidden = !text;
  banner.textContent = text;
  if (mapReady) for (const id of ["village", "town", "city"]) map.setLayoutProperty(id, "text-field", labelField(state.lang));
}

function render() {
  applyStatic();
  if (state.source === "replay") {
    if (state.replay.data) { renderReplayPanel(); showReplayFrame(); }
    return;
  }
  const s = state.snap;
  if (!s) return;
  renderSummary();
  renderList();
  const sel = state.selected && s.fires.find((f) => f.id === state.selected);
  if (sel) { renderDetail(sel); showView("detail-view"); } else showView("summary-view");
  drawMap();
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
    if (wanted) { state.opened = true; state.arrived = true; openFire(wanted); }
    else arrive();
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
  if (mapReady) { map.getSource("burn").setData(EMPTY); drawMap(); }
  const url = new URL(location.href);
  if (source === "live") url.searchParams.delete("source"); else url.searchParams.set("source", source);
  url.searchParams.delete("fire");
  history.replaceState(null, "", url);
  applyStatic();
  if (source !== "replay") {
    showView("summary-view");
    $("#summary").innerHTML = `<p class="sub">${esc(t().loading)}</p>`;
    $("#villages").innerHTML = "";
    $("#fires").innerHTML = "";
    if (state.arrived && mapReady) map.fitBounds(KZ, { padding: panelPadding(), duration: REDUCED ? 0 : 1400 });
  }
  load();
}

/* ---------- my location and the bot link ---------- */
function checkMe() {
  const out = $("#mine-result"), L10n = t();
  out.hidden = false;
  out.className = "mine-result";
  out.textContent = L10n.locating;
  if (!("geolocation" in navigator)) { out.textContent = L10n.noGeo; return; }
  navigator.geolocation.getCurrentPosition(async (pos) => {
    const { latitude: lat, longitude: lon } = pos.coords;
    if (meMarker) meMarker.remove();
    const el = document.createElement("div");
    el.className = "me-dot";
    meMarker = new maplibregl.Marker({ element: el }).setLngLat([lon, lat]).addTo(map);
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
      map.flyTo({ center: [lon, lat], zoom: top ? 11.5 : 8, padding: panelPadding(), duration: REDUCED ? 0 : 1400 });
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

/* ---------- phone bottom sheet: tap or drag the handle ---------- */
function setupSheet() {
  const panel = $("#panel"), handle = $("#sheet-handle");
  const setOpen = (open) => { panel.classList.toggle("open", open); handle.setAttribute("aria-expanded", String(open)); panel.style.height = ""; };
  let startY = null, startH = 0, moved = false;
  handle.addEventListener("pointerdown", (e) => {
    if (!isPhone()) return;
    startY = e.clientY; startH = panel.getBoundingClientRect().height; moved = false;
    panel.classList.add("dragging");
    handle.setPointerCapture(e.pointerId);
  });
  handle.addEventListener("pointermove", (e) => {
    if (startY == null) return;
    const dy = startY - e.clientY;
    if (Math.abs(dy) > 4) moved = true;
    panel.style.height = `${Math.max(innerHeight * 0.3, Math.min(innerHeight * 0.92, startH + dy))}px`;
  });
  const end = () => {
    if (startY == null) return;
    panel.classList.remove("dragging");
    const h = panel.getBoundingClientRect().height;
    startY = null;
    if (!moved) return setOpen(!panel.classList.contains("open"));
    setOpen(h > innerHeight * 0.66);
  };
  handle.addEventListener("pointerup", end);
  handle.addEventListener("pointercancel", end);
}

/* ---------- wiring, once ---------- */
$("#check-me").addEventListener("click", checkMe);
document.querySelectorAll("[data-source]").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.source)));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
  state.lang = b.dataset.lang;
  writePref("sfr-lang", state.lang);
  render();
}));
$("#tl-play").addEventListener("click", toggleReplay);
$("#tl-slider").addEventListener("input", (e) => {
  stopReplay();
  state.replay.idx = Number(e.target.value);
  showReplayFrame();
});
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && state.selected) return closeFire();
  if (state.source !== "replay" || e.target.closest("input, button, a, summary")) return;
  if (e.key === " ") { e.preventDefault(); toggleReplay(); }
  if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
    stopReplay();
    state.replay.idx += e.key === "ArrowRight" ? 1 : -1;
    showReplayFrame();
  }
});
map.on("error", (e) => {
  if (String(e.error?.message || "").toLowerCase().includes("webgl")) {
    const toast = $("#toast");
    toast.textContent = "WebGL2 is required for the map.";
    toast.hidden = false;
  }
});
setupSheet();

applyStatic();
if (state.source !== "replay") $("#summary").innerHTML = `<p class="sub">${esc(t().loading)}</p>`;
load();
setInterval(() => { if (state.source === "live") load(); }, 5 * 60e3);
