/* "What if it burns here?": a fire anywhere on the map, computed on this device. Works with no network. */
const WORDS = {
  ru: {
    open: "А если загорится здесь?", title: "А если загорится здесь?", back: "К радару",
    intro: "Нажмите на карту, где начнётся огонь. Прогноз считает само устройство, связь для этого не нужна.",
    first: "В первый раз нужно скачать карту земли, около 3 МБ. Потом всё работает без связи.",
    banner: "Это расчёт «что если», а не настоящий пожар.",
    loading: "Готовлю карту земли…", noGround: "Карта земли не скачалась. Подключитесь к интернету один раз и нажмите на карту снова.",
    failed: "Не получилось посчитать. Нажмите на карту ещё раз.", computing: "Считаю…",
    reach: (km2) => `За 12 часов сгорит около ${km2} км²`,
    damp: "Трава слишком сырая для такой погоды, огонь не разойдётся.", outside: "Здесь нет карты земли: расчёт работает только для Казахстана.",
    none: "Огонь отсюда не пойдёт: гореть нечему.", snow: "По прогнозу здесь снег, огонь не пойдёт.", noSnow: "Посчитать без снега",
    villages: "Куда дойдёт огонь", safe: "За 12 часов огонь не дойдёт ни до одного села.",
    after: (h, m) => (h ? (m ? `${h} ч ${m} мин` : `${h} ч`) : `${m} мин`), already: "сразу",
    burns: "Что сгорит:", weather: "Погода",
    fromForecast: "По прогнозу Open-Meteo, свой час для каждого часа огня. Сдвиньте любой ползунок, чтобы задать погоду самому.",
    fromHand: "Одна погода на все 12 часов.", useForecast: "Взять прогноз погоды",
    wind: "Ветер", to: (d) => `дует на ${d}`, temp: "Воздух", rh: "Влажность", curing: "Сухость травы",
    dirs: ["север", "северо-восток", "восток", "юго-восток", "юг", "юго-запад", "запад", "северо-запад"],
    strip: "Опашка", stripText: "Проведите вспаханную полосу и посмотрите, удержит ли она огонь.",
    draw: "Провести полосу", redraw: "Провести заново", remove: "Убрать полосу", pickA: "Нажмите на карту, где полоса начнётся.", pickB: "Теперь нажмите, где она закончится.",
    width: "Ширина полосы", held: (names) => `Полоса спасает: ${names}.`, notHeld: "С этой полосой огонь доходит до тех же сёл.", stripNoVillage: "Полоса учтена. Сёл на пути огня не было и без неё.",
    more: (n) => ` и ещё ${n}`, dock: (km2) => `сгорело ${km2} км²`, start: "начало", play: "Воспроизвести", pause: "Пауза",
    limits: "Искры, которые ветер переносит через дорогу или полосу, модель не считает. Настоящий огонь может пройти там, где расчёт его останавливает.",
    unit: "км/ч", minute: "Сколько прошло времени",
    offline: (at) => `Нет связи. Показываю данные, сохранённые на устройстве, на ${at}.`, offlinePlain: "Нет связи. Показываю данные, сохранённые на устройстве.",
    save: "Сохранить для работы без связи", saving: "Сохраняю карту земли и сёла…", saved: "Готово: радар откроется и без связи.", saveFailed: "Не сохранилось. Проверьте связь и попробуйте ещё раз.", install: "Установить приложение",
  },
  kk: {
    open: "Осы жерде өрт шықса ше?", title: "Осы жерде өрт шықса ше?", back: "Радарға",
    intro: "Өрт басталатын жерді картадан басыңыз. Болжамды құрылғының өзі есептейді, байланыс қажет емес.",
    first: "Алғаш рет жер картасын жүктеу керек, шамамен 3 МБ. Кейін бәрі байланыссыз жұмыс істейді.",
    banner: "Бұл шын өрт емес, «егер болса» есебі.",
    loading: "Жер картасын дайындап жатырмын…", noGround: "Жер картасы жүктелмеді. Интернетке бір рет қосылып, картаны қайта басыңыз.",
    failed: "Есептеу мүмкін болмады. Картаны қайта басыңыз.", computing: "Есептеп жатырмын…",
    reach: (km2) => `12 сағатта шамамен ${km2} км² жанады`,
    damp: "Мұндай ауа райында шөп тым дымқыл, өрт тарамайды.", outside: "Мұнда жер картасы жоқ: есеп тек Қазақстан үшін жұмыс істейді.",
    none: "Өрт бұл жерден тарамайды: жанатын ештеңе жоқ.", snow: "Болжам бойынша мұнда қар бар, өрт тарамайды.", noSnow: "Қарсыз есептеу",
    villages: "Өрт қайда жетеді", safe: "12 сағатта өрт бірде-бір ауылға жетпейді.",
    after: (h, m) => (h ? (m ? `${h} сағ ${m} мин` : `${h} сағ`) : `${m} мин`), already: "бірден",
    burns: "Не жанады:", weather: "Ауа райы",
    fromForecast: "Open-Meteo болжамы, өрттің әр сағатына өз ауа райы. Өзіңіз беру үшін кез келген жүгірткіні жылжытыңыз.",
    fromHand: "12 сағатқа бірдей ауа райы.", useForecast: "Ауа райы болжамын алу",
    wind: "Жел", to: (d) => `${d} қарай соғады`, temp: "Ауа", rh: "Ылғалдылық", curing: "Шөптің құрғақтығы",
    dirs: ["солтүстікке", "солтүстік-шығысқа", "шығысқа", "оңтүстік-шығысқа", "оңтүстікке", "оңтүстік-батысқа", "батысқа", "солтүстік-батысқа"],
    strip: "Жер жырту", stripText: "Жыртылған жолақ сызып, оның өртті ұстай алатынын көріңіз.",
    draw: "Жолақ сызу", redraw: "Қайта сызу", remove: "Жолақты алып тастау", pickA: "Жолақ басталатын жерді картадан басыңыз.", pickB: "Енді аяқталатын жерін басыңыз.",
    width: "Жолақтың ені", held: (names) => `Жолақ құтқарады: ${names}.`, notHeld: "Бұл жолақпен де өрт сол ауылдарға жетеді.", stripNoVillage: "Жолақ ескерілді. Онсыз да өрт жолында ауыл болған жоқ.",
    more: (n) => ` және тағы ${n}`, dock: (km2) => `${km2} км² жанды`, start: "басы", play: "Ойнату", pause: "Кідірту",
    limits: "Жел жолдан немесе жолақтан асырып әкететін ұшқындарды модель есептемейді. Шын өрт есеп тоқтатқан жерден де өтіп кетуі мүмкін.",
    unit: "км/сағ", minute: "Өткен уақыт",
    offline: (at) => `Байланыс жоқ. Құрылғыда сақталған деректер көрсетілуде, уақыты ${at}.`, offlinePlain: "Байланыс жоқ. Құрылғыда сақталған деректер көрсетілуде.",
    save: "Байланыссыз жұмыс үшін сақтау", saving: "Жер картасы мен ауылдарды сақтап жатырмын…", saved: "Дайын: радар байланыссыз да ашылады.", saveFailed: "Сақталмады. Байланысты тексеріп, қайталап көріңіз.", install: "Қолданбаны орнату",
  },
  en: {
    open: "What if it burns here?", title: "What if it burns here?", back: "Back to the radar",
    intro: "Tap the map where the fire starts. Your device computes the forecast itself, no connection needed.",
    first: "The first time it downloads the ground map, about 3 MB. After that everything works offline.",
    banner: "This is a what-if calculation, not a real fire.",
    loading: "Preparing the ground map…", noGround: "The ground map did not download. Go online once and tap the map again.",
    failed: "The calculation failed. Tap the map again.", computing: "Computing…",
    reach: (km2) => `About ${km2} km² would burn in 12 hours`,
    damp: "The grass is too damp in this weather, so fire will not spread.", outside: "There is no ground map here: the calculation covers Kazakhstan only.",
    none: "Fire will not spread from here: there is nothing to burn.", snow: "The forecast has snow here, so fire will not spread.", noSnow: "Compute without snow",
    villages: "Where the fire arrives", safe: "The fire reaches no village within 12 hours.",
    after: (h, m) => (h ? (m ? `${h} h ${m} min` : `${h} h`) : `${m} min`), already: "at once",
    burns: "What burns:", weather: "Weather",
    fromForecast: "From the Open-Meteo forecast, hour by hour. Move any slider to set the weather yourself.",
    fromHand: "The same weather for all 12 hours.", useForecast: "Use the forecast",
    wind: "Wind", to: (d) => `blowing ${d}`, temp: "Air", rh: "Humidity", curing: "Grass dryness",
    dirs: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
    strip: "Ploughed strip", stripText: "Draw a ploughed strip and see whether it holds the fire.",
    draw: "Draw a strip", redraw: "Draw it again", remove: "Remove the strip", pickA: "Tap the map where the strip starts.", pickB: "Now tap where it ends.",
    width: "Strip width", held: (names) => `The strip saves ${names}.`, notHeld: "With this strip the fire still reaches the same villages.", stripNoVillage: "The strip is counted in. No village was in the fire's path without it either.",
    more: (n) => ` and ${n} more`, dock: (km2) => `${km2} km² burned`, start: "start", play: "Play", pause: "Pause",
    limits: "Embers blown across a road or a strip are not modelled. A real fire can pass where the calculation stops it.",
    unit: "km/h", minute: "Time since the start",
    offline: (at) => `No connection. Showing the data saved on this device, from ${at}.`, offlinePlain: "No connection. Showing the data saved on this device.",
    save: "Save for offline use", saving: "Saving the ground map and villages…", saved: "Done: the radar now opens without a connection.", saveFailed: "Not saved. Check the connection and try again.", install: "Install the app",
  },
};
export const words = (lang) => WORDS[lang] || WORDS.ru;

const HOURS = 12, ZONES = [1, 3, 6, 12], LEVELS = ["critical", "high", "watch", "later"];
const COVER = ["unknown", "forest", "shrub", "grass", "crop", "built", "sparse", "snow", "water", "wetland", "moss"];
const DRYNESS = [100, 100, 95, 85, 55, 60, 80, 95, 100, 100, 100, 100]; // spread.py, MONTHLY_CURING

/* One worker for the model and for the map tiles. */
let worker = null, version = Promise.resolve(""), nextId = 1;
const waiting = new Map();
/* Takes a promise: a job must not start under one version and be saved under another. */
export function setVersion(v) { version = v.catch(() => ""); }
export async function ask(job, args = {}) {
  const v = await version;
  if (!worker) {
    worker = new Worker("/static/worker.js", { type: "module" });
    worker.onmessage = ({ data }) => {
      const w = waiting.get(data.id);
      waiting.delete(data.id);
      if (data.error) w.reject(new Error(data.error)); else w.resolve(data.result);
    };
    worker.onerror = () => {
      for (const w of waiting.values()) w.reject(new Error("worker failed"));
      waiting.clear();
      worker = null;
    };
  }
  return new Promise((resolve, reject) => {
    const id = nextId++;
    waiting.set(id, { resolve, reject });
    worker.postMessage({ id, job, args: { ...args, version: v } });
  });
}

export function createWhatIf({ map, state, $, esc, num, placeName, coverName, drawMap, padding, dockLabel, setRange, reduced }) {
  const W = () => words(state.lang);
  const s = {
    at: null, hand: { wind: 30, toward: 45, temp: 28, rh: 25 }, curing: DRYNESS[new Date().getMonth()], hourly: null, noSnow: false,
    strip: null, width: 8, drawing: null, result: null, idx: 0, timer: null, turn: 0, note: "", started: null, busy: false,
    running: false, again: false, fit: false, held: false,
  };

  function weather() {
    if (s.hourly) return s.hourly.map((h) => (s.noSnow ? { ...h, snow: 0 } : h));
    const { wind, toward, temp, rh } = s.hand;
    return Array.from({ length: HOURS }, () => ({ wind, from: (toward + 180) % 360, temp, rh, snow: 0 }));
  }

  async function forecast([lat, lon]) {
    const q = new URLSearchParams({ latitude: lat.toFixed(2), longitude: lon.toFixed(2), forecast_hours: HOURS, wind_speed_unit: "kmh",
      hourly: "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,snow_depth" });
    const r = await fetch(`https://api.open-meteo.com/v1/forecast?${q}`, { signal: AbortSignal.timeout(6000) });
    if (!r.ok) throw new Error(r.status);
    const h = (await r.json()).hourly;
    if (h.time.length < HOURS || h.wind_speed_10m.some((v) => v == null)) throw new Error("short forecast");
    return h.time.map((_, i) => ({ wind: h.wind_speed_10m[i], from: h.wind_direction_10m[i], temp: h.temperature_2m[i], rh: h.relative_humidity_2m[i], snow: h.snow_depth?.[i] || 0 }));
  }

  async function start(at, { useForecast = true } = {}) {
    s.at = at;
    s.started = new Date().toISOString();
    s.noSnow = false;
    s.hourly = null;
    s.strip = null;
    s.result = null;
    const turn = ++s.turn;
    s.busy = true;
    render();
    show();
    if (useForecast && navigator.onLine) {
      const got = await forecast(at).catch(() => null);
      if (turn !== s.turn) return;
      s.hourly = got;
      if (got) s.hand = { wind: Math.round(got[0].wind), toward: Math.round(got[0].from + 180) % 360, temp: Math.round(got[0].temp), rh: Math.round(got[0].rh) };
    }
    return compute(true);
  }

  /* One run at a time: while the worker is busy, only the latest wish is remembered. */
  async function compute(fit = false) {
    if (!s.at) return;
    stop();
    s.fit ||= fit;
    s.busy = true;
    note(W().computing);
    if (s.running) { s.again = true; return; }
    s.running = true;
    do {
      s.again = false;
      await runOnce(s.turn);
    } while (s.again && s.at);
    s.running = false;
  }

  async function runOnce(turn) {
    const strip = s.strip?.length === 2 ? { points: s.strip, width: s.width } : null;
    const current = () => turn === s.turn && state.source === "whatif";
    try {
      const result = await ask("run", { front: [s.at], weather: weather(), curing: s.curing, strip, hours: HOURS });
      if (!current()) return;
      Object.assign(s, { result, busy: s.again, note: "", idx: result.frames.length });
      render();
      show();
      if (s.fit) fitZone();
      s.fit = false;
    } catch (e) {
      if (!current()) return;
      s.busy = false;
      s.note = /ground|fetch/i.test(e.message) ? W().noGround : W().failed;
      render();
    }
  }

  function note(text) { s.note = text; const el = $("#wi-note"); if (el) { el.textContent = text; el.hidden = !text; } }

  function level(eta) { return LEVELS[ZONES.findIndex((h) => eta <= h)]; }
  function after(eta) {
    const min = Math.round((eta * 60) / 5) * 5;
    return min ? W().after(Math.floor(min / 60), min % 60) : W().already;
  }
  const spreads = () => s.result && s.result.burned.km2 > 1;

  /* The same shape a satellite fire has, so the map draws both the same way. */
  function show() {
    if (state.source !== "whatif") return;
    const hour = s.idx / 4, r = s.result, plus = (h) => new Date(Date.parse(s.started) + h * 3600e3).toISOString();
    const frame = r && s.idx ? r.frames[s.idx - 1] : null;
    const full = r && s.idx === r.frames.length;
    const cones = !spreads() ? [] : full
      ? ZONES.map((h) => ({ hour: h, at: plus(h), polygons: r.frames[h * 4 - 1].polygons }))
      : [...ZONES.filter((h) => h < hour).map((h) => ({ hour: h, at: plus(h), polygons: r.frames[h * 4 - 1].polygons })),
        ...(frame ? [{ hour: ZONES.find((h) => hour <= h), at: plus(hour), polygons: frame.polygons }] : [])];
    state.snap = !s.at ? null : { source: "whatif", horizons: ZONES, fires: [{
      id: "whatif", lat: s.at[0], lon: s.at[1], industrial: false, level: "none", stopped_by: null, cones,
      hotspots: [{ lat: s.at[0], lon: s.at[1] }], hotspot_count: 1,
      threats: r ? r.villages.map((v) => ({ ...v, level: v.eta <= hour ? level(v.eta) : "near" })) : [],
    }] };
    const line = s.strip?.length === 2 ? [{ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: s.strip.map(([a, b]) => [b, a]) } }] : [];
    const dots = (s.strip || []).map(([a, b]) => ({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [b, a] } }));
    map.getSource("strip")?.setData({ type: "FeatureCollection", features: [...line, ...dots] });
    drawMap();
    $("#timeline").hidden = !spreads();
    if (spreads()) {
      dockLabel(s.idx ? after(hour) : W().start, W().dock(num(frame?.km2 || 0, 0)));
      setRange(s.idx, r.frames.length);
    }
  }

  function fitZone() {
    const pts = spreads() ? s.result.frames.at(-1).polygons.flatMap((p) => p[0]) : [];
    if (!pts.length) return map.flyTo({ center: [s.at[1], s.at[0]], zoom: 9, padding: padding(), duration: reduced ? 0 : 1200 });
    let [w, so, e, n] = [180, 90, -180, -90];
    for (const [x, y] of pts) { w = Math.min(w, x); e = Math.max(e, x); so = Math.min(so, y); n = Math.max(n, y); }
    map.fitBounds([[w, so], [e, n]], { padding: padding(), maxZoom: 11, duration: reduced ? 0 : 1200 });
  }

  const slider = (id, label, value, min, max, text) => `
    <label class="knob" for="wi-${id}"><span>${esc(label)}</span><output id="wi-${id}-out">${esc(text)}</output>
      <input type="range" id="wi-${id}" data-knob="${id}" min="${min}" max="${max}" value="${value}" style="--p:${((value - min) / (max - min)) * 100}%"></label>`;
  const text = {
    wind: (v) => `${v} ${W().unit}`, toward: (v) => W().to(W().dirs[Math.round(v / 45) % 8]),
    temp: (v) => `${v}°`, rh: (v) => `${v}%`, curing: (v) => `${v}%`, width: (v) => `${v} ${state.lang === "en" ? "m" : "м"}`,
  };

  function outcome() {
    const L = W(), r = s.result;
    if (!r) return "";
    if (!spreads()) {
      const snow = r.cover && s.hourly?.some((h) => h.snow >= 0.02) && !s.noSnow;
      return `<p class="calm">${esc(snow ? L.snow : r.cover === 0 ? L.outside : [5, 7, 8].includes(r.cover) ? L.none : L.damp)}</p>${snow ? `<div class="actions"><button class="btn primary" id="wi-nosnow">${esc(L.noSnow)}</button></div>` : ""}`;
    }
    const mix = r.burned.mix.slice(0, 4).map(([c, v]) => `${coverName(COVER[c])} ${v}%`).join(", ");
    return `<div class="hero"><p class="big">${esc(L.reach(num(r.burned.km2, 0)))}</p><p class="sub">${esc(L.burns)} ${esc(mix)}.</p></div>
      <h3 class="h">${esc(L.villages)}</h3>
      ${r.villages.length ? `<ol class="rows whatif-rows">${r.villages.slice(0, 40).map((v) => `<li><button class="row" data-lat="${v.lat}" data-lon="${v.lon}" data-eta="${v.eta}">
        <span class="eta ${level(v.eta)}">${esc(after(v.eta))}</span><span class="name">${esc(placeName(v))}</span><span></span></button></li>`).join("")}</ol>` : `<p class="sub">${esc(L.safe)}</p>`}`;
  }

  function stripResult() {
    const L = W(), r = s.result;
    if (s.strip?.length !== 2 || !r || s.busy) return "";
    const names = r.spared.map(placeName);
    if (names.length) return `<p class="mine-result none">${esc(L.held(names.slice(0, 4).join(", ") + (names.length > 4 ? L.more(names.length - 4) : "")))}</p>`;
    return `<p class="mine-result">${esc(r.villages.length ? L.notHeld : L.stripNoVillage)}</p>`;
  }

  function render() {
    if (state.source !== "whatif") return;
    if (s.held) { // a slider is under the finger: refresh the answer around it, leave the slider alone
      note(s.note);
      $("#wi-outcome").innerHTML = outcome();
      $("#wi-outcome").hidden = !s.result;
      if ($("#wi-strip-result")) $("#wi-strip-result").innerHTML = stripResult();
      return;
    }
    const L = W(), h = s.hand;
    const focus = document.activeElement?.id;
    $("#whatif-view").innerHTML = `
      <button class="back" id="wi-back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>${esc(L.back)}</button>
      <h2 class="rp-title">${esc(L.title)}</h2>
      ${s.at ? "" : `<p class="sub">${esc(L.intro)}</p><p class="note">${esc(L.first)}</p>`}
      <p class="note" id="wi-note" role="status" ${s.note ? "" : "hidden"}>${esc(s.note)}</p>
      <div class="view" id="wi-outcome" ${s.result ? "" : "hidden"}>${outcome()}</div>
      <h3 class="h">${esc(L.weather)}</h3>
      <p class="note">${esc(s.hourly ? L.fromForecast : L.fromHand)}</p>
      <div class="knobs">
        ${slider("wind", L.wind, h.wind, 0, 80, text.wind(h.wind))}
        <label class="knob dial" for="wi-toward"><svg viewBox="0 0 24 24" aria-hidden="true" style="transform:rotate(${h.toward}deg)"><path d="M12 20V4M6 10l6-6 6 6"/></svg><output id="wi-toward-out">${esc(text.toward(h.toward))}</output>
          <input type="range" id="wi-toward" data-knob="toward" min="0" max="359" value="${h.toward}" aria-label="${esc(L.wind)}" style="--p:${h.toward / 3.59}%"></label>
        ${slider("temp", L.temp, h.temp, -20, 45, text.temp(h.temp))}
        ${slider("rh", L.rh, h.rh, 5, 100, text.rh(h.rh))}
        ${slider("curing", L.curing, s.curing, 20, 100, text.curing(s.curing))}
      </div>
      ${s.at && !s.hourly && navigator.onLine ? `<div class="actions"><button class="btn" id="wi-forecast">${esc(L.useForecast)}</button></div>` : ""}
      ${s.at ? `<h3 class="h">${esc(L.strip)}</h3>
      <p class="note" id="wi-strip-text">${esc(s.drawing === 0 ? L.pickA : s.drawing === 1 ? L.pickB : L.stripText)}</p>
      <div id="wi-strip-result">${stripResult()}</div>
      <div class="actions"><button class="btn" id="wi-draw" aria-pressed="${s.drawing != null}">${esc(s.strip?.length === 2 ? L.redraw : L.draw)}</button>
        ${s.strip?.length === 2 ? `<button class="btn" id="wi-remove">${esc(L.remove)}</button>` : ""}</div>
      ${s.strip?.length === 2 ? `<div class="knobs">${slider("width", L.width, s.width, 2, 40, text.width(s.width))}</div>` : ""}
      <p class="note">${esc(L.limits)}</p>` : ""}`;
    if (focus?.startsWith("wi-")) document.getElementById(focus)?.focus({ preventScroll: true });
  }

  $("#whatif-view").addEventListener("pointerdown", (e) => { if (e.target.dataset.knob) s.held = true; });
  for (const up of ["pointerup", "pointercancel"]) {
    addEventListener(up, () => { if (s.held) { s.held = false; setTimeout(render, 0); } });
  }

  $("#whatif-view").addEventListener("input", (e) => {
    const id = e.target.dataset.knob;
    if (!id) return;
    const v = Number(e.target.value);
    e.target.style.setProperty("--p", `${((v - e.target.min) / (e.target.max - e.target.min)) * 100}%`);
    $(`#wi-${id}-out`).textContent = text[id](v);
    if (id === "toward") e.target.parentElement.querySelector("svg").style.transform = `rotate(${v}deg)`;
    if (id === "curing" || id === "width") s[id] = v;
    else { s.hand[id] = v; s.hourly = null; }
    compute(); // skips ahead to the latest value by itself while a run is going
  });

  $("#whatif-view").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.id === "wi-back") return leave();
    if (b.id === "wi-nosnow") { s.noSnow = true; return compute(true); }
    if (b.id === "wi-forecast") return start(s.at);
    if (b.id === "wi-remove") { s.strip = null; s.drawing = null; return compute(); }
    if (b.id === "wi-draw") {
      s.drawing = s.drawing == null ? 0 : null;
      s.strip = null;
      render();
      show();
      return;
    }
    if (b.dataset.eta) {
      stop();
      s.idx = Math.min(s.result.frames.length, Math.max(1, Math.ceil(Number(b.dataset.eta) * 4)));
      show();
      map.easeTo({ center: [Number(b.dataset.lon), Number(b.dataset.lat)], padding: padding(), duration: reduced ? 0 : 700 });
    }
  });

  let leave = () => {};
  map.on("click", (e) => {
    if (state.source !== "whatif") return;
    const at = [e.lngLat.lat, e.lngLat.lng];
    if (s.drawing == null) return start(at);
    s.strip = [...(s.strip || []), at];
    s.drawing = s.strip.length === 2 ? null : 1;
    render();
    show();
    if (s.strip.length === 2) compute();
  });

  function stop() {
    clearInterval(s.timer);
    s.timer = null;
    $("#tl-play").classList.remove("on");
    $("#tl-play").setAttribute("aria-label", W().play);
  }
  function toggle() {
    if (s.timer) return stop();
    if (!s.result) return;
    if (s.idx >= s.result.frames.length) s.idx = 0;
    $("#tl-play").classList.add("on");
    $("#tl-play").setAttribute("aria-label", W().pause);
    s.timer = setInterval(() => {
      if (s.idx >= s.result.frames.length) return stop();
      s.idx += 1;
      show();
    }, 110);
  }
  return {
    render, show, stop, toggle, start,
    set(i) { if (s.result) { s.idx = Math.max(0, Math.min(i, s.result.frames.length)); show(); } },
    step(d) { this.set(s.idx + d); },
    reset() { s.turn++; stop(); Object.assign(s, { at: null, result: null, strip: null, drawing: null, hourly: null, note: "", busy: false, again: false, fit: false, held: false }); map.getSource("strip")?.setData({ type: "FeatureCollection", features: [] }); },
    onLeave(fn) { leave = fn; },
    debug: s,
  };
}
