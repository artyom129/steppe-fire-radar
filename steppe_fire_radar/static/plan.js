/* What to do about one village in the path of a fire: where to plough and which way out, in plain words and on the map.
   Everything is worked out on the device by static/shield.js and static/escape.js. */
import { ask } from "./whatif.js";

const CREWS = [1, 2, 3, 5], TRACTOR = { swath: 3, speed: 8, delay: 0.5 }, FRONT_MS = 2 * 3600e3, EMPTY = { type: "FeatureCollection", features: [] };
const AROUND_KM = 100, SAME_PASS_H = 6, AGAIN_MS = 5 * 60e3;

const WORDS = {
  ru: {
    hint: "Нажмите на село: радар покажет, где вспахать полосу и по какой дороге уехать.",
    ploughBy: (t) => `Начать пахать до ${t}`, leaveBy: (t) => `Выехать до ${t}`,
    side: ["к северу", "к северо-востоку", "к востоку", "к юго-востоку", "к югу", "к юго-западу", "к западу", "к северо-западу"].map((s) => `${s} от села`), around: "вокруг села",
    dir: ["на север", "на северо-восток", "на восток", "на юго-восток", "на юг", "на юго-запад", "на запад", "на северо-запад"],
    crew: { 1: "Один трактор управится", 2: "Два трактора управятся", 3: "Три трактора управятся", 5: "Пять тракторов управятся" },
    crewFor: { 1: "одного трактора", 2: "двух тракторов", 3: "трёх тракторов", 5: "пяти тракторов" },
    strip: (km, side, width, crew, work, at) => `Полоса ${km} ${side}, шириной ${width}\u00a0м. ${crew} за ${work}, огонь подойдёт к ней к ${at}.`,
    beside: "Часть полосы идёт вдоль дороги: сама дорога для такого огня узкая, плуг её расширяет.",
    also: (names) => `Эта же полоса закрывает: ${names}.`,
    late: "Вспахать полосу не успеть", lateText: (km, work, crew, eta) => `Нужно ${km} полосы, это ${work} работы для ${crew}, а огонь будет у села к ${eta}.`,
    noTime: (eta) => `Огонь слишком близко и будет у села к ${eta}: закончить полосу не успеть.`,
    holds: (t) => `По прогнозу полоса держит огонь до ${t}, дальше прогноза нет.`,
    rough: "Полосе мешает лес", roughText: "Со стороны огня лес или камыш, трактор там не пройдёт.",
    leaks: "Такой огонь полоса не удержит", leaksText: "Расчёт не нашёл полосы, которую он не перейдёт.",
    apart: "Огонь подойдёт близко", apartText: "По расчёту он обойдёт само село, поэтому полосу радар не подбирает. Дорогу проверьте заранее.",
    way: (to, km, dir, by) => `Ближайшее село в стороне от огня: ${to}, ${km} ${dir}${by ? `, дорога ${by}` : ""}.`, out: (km, dir, by) => `Из зоны огня: ${km} ${dir}${by ? `, дорога ${by}` : ""}.`,
    detour: (t) => `Потом эту дорогу перережет огонь, объезд останется до ${t}.`, lastWay: "Потом огонь перережет все выезды.",
    leaveNow: "Выезжайте сейчас", openTill: (t) => `По расчёту эта дорога открыта до ${t}.`,
    cut: (list) => `Огонь выйдет на дороги: ${list}.`, cutAt: (ref, t) => `${ref} к ${t}`,
    noRoad: "Выезд по карте не найден", noRoadText: "В OpenStreetMap это село не связано дорогой с остальной сетью.",
    closed: "По расчёту выезды уже перекрыты", here: "По расчёту огонь уже у села.", call: "Звоните 112.",
    noWay: "Выезд посчитать не получилось", noStrip: "Полосу посчитать не получилось", again: "Закройте село и откройте ещё раз.",
    tractors: "Тракторов", gpx: "Скачать полосу (GPX)", passes: (w, n) => `${w} м, проходов: ${n}`,
    key: "На карте белая линия показывает полосу, голубая дорогу. Зоны огня пересчитаны с полосой.", keyStrip: "На карте белая линия показывает полосу. Зоны огня пересчитаны с полосой.", keyRoad: "На карте голубая линия показывает дорогу.", others: (n) => `Соседние пожары тоже учтены: ${n}.`,
    note: "Это расчёт, а не приказ: решения об опашке и эвакуации принимают МЧС и акимат. Дым, летящие искры и закрытые дороги не учтены.",
    busy: "Считаю полосу и выезд…", failed: "Посчитать не получилось. Закройте село и откройте ещё раз.", over: "Прогноз этого пожара уже закончился. Нужен свежий снимок со спутника.",
    m: "м", km: "км", min: "мин", hour: "ч",
  },
  kk: {
    hint: "Ауылды басыңыз: радар қай жерді жыртып, қай жолмен кету керегін көрсетеді.",
    ploughBy: (t) => `Жыртуды бастаудың соңғы уақыты: ${t}`, leaveBy: (t) => `Ауылдан шығудың соңғы уақыты: ${t}`,
    side: ["солтүстігінде", "солтүстік-шығысында", "шығысында", "оңтүстік-шығысында", "оңтүстігінде", "оңтүстік-батысында", "батысында", "солтүстік-батысында"].map((s) => `ауылдың ${s}`), around: "ауылдың айналасында",
    dir: ["солтүстік", "солтүстік-шығыс", "шығыс", "оңтүстік-шығыс", "оңтүстік", "оңтүстік-батыс", "батыс", "солтүстік-батыс"].map((s) => `${s} бағытында`),
    crew: { 1: "Бір трактор", 2: "Екі трактор", 3: "Үш трактор", 5: "Бес трактор" }, crewFor: { 1: "бір трактор", 2: "екі трактор", 3: "үш трактор", 5: "бес трактор" },
    strip: (km, side, width, crew, work, at) => `Жолақ ${side}, ұзындығы ${km}, ені ${width}\u00a0м. ${crew} ${work} ішінде үлгереді, өрт оған ${at} шамасында жетеді.`,
    beside: "Жолақтың бір бөлігі жол бойымен өтеді: мұндай өртке жолдың өзі тар, соқа оны кеңейтеді.",
    also: (names) => `Бұл жолақ мына ауылдарды да қорғайды: ${names}.`,
    late: "Жолақ жыртып үлгеру мүмкін емес", lateText: (km, work, crew, eta) => `${km} жолақ керек, бұл ${crew} үшін ${work} жұмыс, ал өрт ауылға ${eta} шамасында жетеді.`,
    noTime: (eta) => `Өрт тым жақын, ауылға ${eta} шамасында жетеді: жолақты аяқтап үлгеру мүмкін емес.`,
    holds: (t) => `Жолақ өртті болжамның соңына дейін (${t}) ұстайды, одан кейінгі болжам жоқ.`,
    rough: "Жолаққа орман кедергі", roughText: "Өрт жағында орман немесе қамыс бар, трактор ол жерден өте алмайды.",
    leaks: "Мұндай өртті жолақ ұстай алмайды", leaksText: "Есеп бұл өрт өтпейтін жолақты таппады.",
    apart: "Өрт ауылға жақын келеді", apartText: "Есеп бойынша ол ауылды айналып өтеді, сондықтан жолақ таңдалмайды. Жолды алдын ала тексеріңіз.",
    way: (to, km, dir, by) => `Өрт жетпейтін ең жақын ауыл: ${to}, ${dir} ${km}${by ? `, ${by} жолы` : ""}.`, out: (km, dir, by) => `Өрт аймағынан шығу: ${dir} ${km}${by ? `, ${by} жолы` : ""}.`,
    detour: (t) => `Кейін бұл жолды өрт кеседі. Айналма жолмен шығудың соңғы уақыты: ${t}.`, lastWay: "Кейін барлық шығар жолды өрт кеседі.",
    leaveNow: "Ауылдан қазір шығыңыз", openTill: (t) => `Есеп бойынша бұл жол ашық болатын соңғы уақыт: ${t}.`,
    cut: (list) => `Өрт мына жолдарға шығады: ${list}.`, cutAt: (ref, t) => `${ref} ${t} шамасында`,
    noRoad: "Картадан шығар жол табылмады", noRoadText: "OpenStreetMap картасында бұл ауылды жол желісімен қосатын жол жоқ.",
    closed: "Есеп бойынша шығар жолдар жабылып қойды", here: "Есеп бойынша өрт ауылға жетіп қойды.", call: "112 нөміріне қоңырау шалыңыз.",
    noWay: "Шығар жолды есептеу мүмкін болмады", noStrip: "Жолақты есептеу мүмкін болмады", again: "Ауылды жауып, қайта ашыңыз.",
    tractors: "Трактор саны", gpx: "Жолақты жүктеп алу (GPX)", passes: (w, n) => `${w} м, өту саны: ${n}`,
    key: "Картада ақ сызық жолақты, көгілдір сызық жолды көрсетеді. Өрт аймақтары жолақпен қайта есептелді.", keyStrip: "Картада ақ сызық жолақты көрсетеді. Өрт аймақтары жолақпен қайта есептелді.", keyRoad: "Картада көгілдір сызық жолды көрсетеді.", others: (n) => `Көрші өрттер де ескерілді: ${n}.`,
    note: "Бұл есеп, бұйрық емес: жер жырту мен эвакуация туралы шешімді ТЖМ мен әкімдік қабылдайды. Түтін, ұшқан ұшқын және жабық жолдар ескерілмеген.",
    busy: "Жолақ пен шығар жол есептеліп жатыр…", failed: "Есептеу мүмкін болмады. Ауылды жауып, қайта ашыңыз.", over: "Бұл өрттің болжамы аяқталды. Спутниктің жаңа суреті керек.",
    m: "м", km: "км", min: "мин", hour: "сағ",
  },
  en: {
    hint: "Tap a village to see where to plough a strip and which road to leave by.",
    ploughBy: (t) => `Start ploughing by ${t}`, leaveBy: (t) => `Leave by ${t}`,
    side: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"].map((s) => `${s} of the village`), around: "around the village",
    dir: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
    crew: { 1: "One tractor needs", 2: "Two tractors need", 3: "Three tractors need", 5: "Five tractors need" }, crewFor: { 1: "one tractor", 2: "two tractors", 3: "three tractors", 5: "five tractors" },
    strip: (km, side, width, crew, work, at) => `A strip of ${km} ${side}, ${width}\u00a0m wide. ${crew} ${work}, and the fire gets to it by ${at}.`,
    beside: "Part of it runs along a road that is too narrow to hold this fire on its own, so the plough widens it.",
    also: (names) => `The same strip also shields ${names}.`,
    late: "There is no time to plough", lateText: (km, work, crew, eta) => `It takes ${km} of strip, ${work} of work for ${crew}, and the fire is at the village by ${eta}.`,
    noTime: (eta) => `The fire is too close: it is at the village by ${eta}, before the strip can be finished.`,
    holds: (t) => `By the forecast the strip holds until ${t}, and there is no forecast after that.`,
    rough: "Forest is in the way of a strip", roughText: "There is forest or reeds on the side of the fire, and a tractor does not get through.",
    leaks: "A strip does not hold this fire", leaksText: "The estimate found no strip that it would not cross.",
    apart: "The fire comes close", apartText: "By this estimate it goes around the village itself, so no strip is worked out. Check the road in advance.",
    way: (to, km, dir, by) => `Nearest village clear of the fire: ${to}, ${km} ${dir}${by ? ` by road ${by}` : ""}.`, out: (km, dir, by) => `Out of the fire's way: ${km} ${dir}${by ? ` by road ${by}` : ""}.`,
    detour: (t) => `After that the fire cuts this road, and a detour stays open until ${t}.`, lastWay: "After that the fire cuts every way out.",
    leaveNow: "Leave now", openTill: (t) => `By this estimate the road stays open until ${t}.`,
    cut: (list) => `The fire comes to these roads: ${list}.`, cutAt: (ref, t) => `${ref} by ${t}`,
    noRoad: "No way out found on the map", noRoadText: "OpenStreetMap has no road that joins this village to the network.",
    closed: "By this estimate every way out is already cut", here: "By this estimate the fire is already at the village.", call: "Call 112.",
    noWay: "The way out could not be worked out", noStrip: "The strip could not be worked out", again: "Close the village and open it again.",
    tractors: "Tractors", gpx: "Download the strip (GPX)", passes: (w, n) => `${w} m, passes: ${n}`,
    key: "On the map the white line is the strip and the blue one is the road. The fire zones are worked out with the strip in place.", keyStrip: "On the map the white line is the strip. The fire zones are worked out with it in place.", keyRoad: "On the map the blue line is the road.", others: (n) => `Fires nearby are counted too: ${n}.`,
    note: "This is an estimate, not an order: emergency services and local authorities decide on ploughing and evacuation. Smoke, flying embers and closed roads are not counted.",
    busy: "Working out the strip and the way out…", failed: "That did not work. Close the village and open it again.", over: "The forecast for this fire has run out. It needs a fresh satellite pass.",
    m: "m", km: "km", min: "min", hour: "h",
  },
};

const xml = (s) => String(s).replace(/[<>&"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" })[c]);
const compass = (deg) => Math.round(deg / 45) % 8;

/* The strip as a track for a navigator in the cab. */
export function gpx(name, strips, label) {
  const tracks = strips.map((s) => `<trk><name>${xml(`${name}: ${label(s.width, s.passes)}`)}</name><trkseg>${s.points.map(([lat, lon]) => `<trkpt lat="${lat.toFixed(5)}" lon="${lon.toFixed(5)}"/>`).join("")}</trkseg></trk>`);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Steppe Fire Radar" xmlns="http://www.topografix.com/GPX/1/1">\n${tracks.join("\n")}\n</gpx>\n`;
}

/* Which side of the village the strip is on, as a compass sector; null when it wraps around. */
export function sideOf({ lat, lon }, strips) {
  let north = 0, east = 0, total = 0;
  for (const { points } of strips) {
    for (let i = 1; i < points.length; i++) {
      const [[a, b], [c, d]] = [points[i - 1], points[i]], k = Math.cos((lat * Math.PI) / 180), len = Math.hypot(c - a, (d - b) * k);
      const y = (a + c) / 2 - lat, x = ((b + d) / 2 - lon) * k, away = Math.hypot(x, y) || 1;
      north += (y / away) * len;
      east += (x / away) * len;
      total += len;
    }
  }
  return Math.hypot(north, east) < 0.4 * total ? null : compass(((Math.atan2(east, north) * 180) / Math.PI + 360) % 360);
}

/* The ground the server's forecast gives a fire: south, west, north, east. */
function boxOf(fire) {
  const cone = fire.cones.at(-1), points = cone?.polygons?.length ? cone.polygons.flatMap((p) => p[0]) : cone?.ring || fire.hotspots.map((h) => [h.lon, h.lat]);
  const lons = points.map((p) => p[0]), lats = points.map((p) => p[1]);
  return [Math.min(...lats), Math.min(...lons), Math.max(...lats), Math.max(...lons)];
}

/* The chosen fire first, then the others whose ground is near its own: a road or a strip has to reckon with all of them.
   `shift` is the hours from the last pass over the chosen fire to the last pass over this one. */
export function firesAround(fire, all) {
  const wx = (f) => f.steps.map(({ weather: w }) => ({ wind: w.wind_kmh, from: w.wind_from_deg, temp: w.temp_c, rh: w.rh, snow: w.snow_m }));
  const seen = (f) => Date.parse(f.last_seen), main = wx(fire), [south, west, north, east] = boxOf(fire), k = Math.cos((fire.lat * Math.PI) / 180);
  const near = (f) => {
    const [s, w, n, e] = boxOf(f);
    return 111.195 * Math.hypot(Math.max(0, s - north, south - n), Math.max(0, w - east, west - e) * k) <= AROUND_KM;
  };
  return [fire, ...all.filter((f) => f.id !== fire.id && !f.industrial && f.steps.length && near(f))].map((f) => {
    const shift = (seen(f) - seen(fire)) / 3600e3, weather = wx(f);
    // seen a little earlier, so its forecast ends sooner: the hours after that come from the chosen fire
    if (shift < 0 && shift > -SAME_PASS_H) for (let h = weather.length; h < main.length - shift; h++) weather.push(main[Math.min(main.length - 1, Math.floor(h + shift))]);
    return { id: f.id, front: f.hotspots.filter((h) => seen(f) - Date.parse(h.acquired) <= FRONT_MS).map((h) => [h.lat, h.lon]), weather, curing: f.curing, shift };
  });
}

export function createPlan({ map, state, esc, num, clock, placeName, drawMap, padding, reduced, ready }) {
  const L = () => WORDS[state.lang];
  let open = null, turn = 0, crew = 1, later = 0;

  const zero = () => Date.parse(open.fire.last_seen);
  const at = (h) => clock(new Date(Math.floor((zero() + h * 3600e3) / 300e3) * 300e3).toISOString()); // down to five minutes, on the safe side
  const length = (km) => (km < 0.95 ? `${Math.max(50, Math.round(km * 20) * 50)}\u00a0${L().m}` : `${num(km)}\u00a0${L().km}`);
  const lasting = (h) => {
    const m = Math.max(5, Math.ceil(h * 12) * 5);
    return m < 60 ? `${m}\u00a0${L().min}` : `${Math.floor(m / 60)}\u00a0${L().hour}${m % 60 ? ` ${m % 60}\u00a0${L().min}` : ""}`;
  };

  function stripPart() {
    const W = L(), s = open.shield, part = (title, text, more = "") => `<div class="do"><h4>${title}</h4><p>${text}</p>${more}</div>`;
    if (!s) return part(esc(W.noStrip), esc(W.again));
    if (s.why === "here") return "";
    const pick = `<div class="tools"><span id="plan-crew">${esc(W.tractors)}</span><div class="seg seg-small" role="group" aria-labelledby="plan-crew">${CREWS.map((n) => `<button data-crew="${n}" aria-pressed="${n === crew}">${n}</button>`).join("")}</div></div>`;
    if (s.why === "late" && s.cheapest) return part(esc(W.late), esc(W.lateText(length(s.cheapest.km), lasting(s.cheapest.work), W.crewFor[crew], at(s.eta))), pick);
    if (!s.ok) return part(esc(W[s.why]), esc(s.why === "late" ? W.noTime(at(s.eta)) : W[`${s.why}Text`]));
    const side = sideOf(open.village, s.strips), widths = [...new Set(s.strips.map((x) => x.width))].sort((a, b) => a - b);
    const also = s.saved.filter((id) => id !== open.village.id).map((id) => open.fire.threats.find((v) => v.id === id)).filter(Boolean).map(placeName);
    const says = [
      W.strip(length(s.km), side == null ? W.around : W.side[side], widths.length > 1 ? `${widths[0]}–${widths.at(-1)}` : widths[0], W.crew[crew], lasting(s.work), at(s.fireAt)),
      s.strips.some((x) => x.beside) && W.beside, W.holds(at(open.fire.steps.length)), also.length && W.also(also.join(", ")),
    ];
    return part(`<i class="line strip"></i>${esc(W.ploughBy(at(s.startBy)))}`, says.filter(Boolean).map(esc).join(" "), `${pick}<div class="tools"><button class="btn" data-gpx>${esc(W.gpx)}</button></div>`);
  }

  function wayPart() {
    const W = L(), w = open.way;
    if (!w) return `<div class="do"><h4>${esc(W.noWay)}</h4><p>${esc(W.again)}</p></div>`;
    if (w.clear) return "";
    if (!w.road) return `<div class="do"><h4>${esc(W.noRoad)}</h4><p>${esc(W.noRoadText)} ${esc(W.call)}</p></div>`;
    if (!w.open) return `<div class="do"><h4>${esc(W.closed)}</h4><p>${esc(W.call)}</p></div>`;
    const km = length(w.km), dir = W.dir[compass(w.heading)], by = w.by.slice(0, 3).join(", ");
    const after = w.urgent ? (Number.isFinite(w.until) ? W.openTill(at(w.until)) : "") : w.last - w.until > 0.25 ? W.detour(at(w.last)) : w.roads ? W.lastWay : "";
    const cut = open.roads.slice(0, 4).map((r) => W.cutAt(r.ref, at(r.hour))).join(", ");
    return `<div class="do"><h4><i class="line road"></i>${esc(w.urgent ? W.leaveNow : W.leaveBy(at(w.until)))}</h4>
      <p>${esc(w.to ? W.way(placeName(w.to), km, dir, by) : W.out(km, dir, by))} ${esc(after)} ${w.urgent ? esc(W.call) : ""}</p>${cut ? `<p>${esc(W.cut(cut))}</p>` : ""}</div>`;
  }

  function html() {
    const W = L();
    if (open.state !== "ready") return `<p class="${open.state === "busy" ? "note" : "said"}">${esc(W[open.state])}</p>`;
    const strip = stripPart(), way = wayPart(), saved = open.shield?.ok; // no strip in time: leaving comes first
    return `${open.shield?.why === "here" ? `<p class="said">${esc(W.here)}</p>` : ""}${saved ? strip + way : way + strip}
      <p class="note">${esc(saved ? (open.way?.line ? W.key : W.keyStrip) : open.way?.line ? W.keyRoad : "")} ${open.others ? esc(W.others(open.others)) : ""} ${esc(W.note)}</p>`;
  }

  function render() {
    for (const b of document.querySelectorAll("[data-plan]")) {
      const on = open && b.dataset.plan === String(open.village.id), slot = b.nextElementSibling;
      const focus = slot.contains(document.activeElement) ? document.activeElement : null, held = focus?.dataset.crew ? `[data-crew="${focus.dataset.crew}"]` : focus ? "[data-gpx]" : "";
      b.setAttribute("aria-expanded", String(!!on));
      slot.hidden = !on;
      slot.innerHTML = on ? html() : "";
      if (!on) continue;
      if (held) slot.querySelector(held)?.focus(); // the keyboard stays where it was
      slot.querySelectorAll("[data-crew]").forEach((x) => x.addEventListener("click", () => { crew = Number(x.dataset.crew); compute(false); }));
      slot.querySelector("[data-gpx]")?.addEventListener("click", save);
    }
  }

  function save() {
    const name = placeName(open.village), url = URL.createObjectURL(new Blob([gpx(name, open.shield.strips, L().passes)], { type: "application/gpx+xml" }));
    Object.assign(document.createElement("a"), { href: url, download: `${name.replace(/[^\p{L}\p{N}]+/gu, "-")}.gpx` }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10e3);
  }

  function draw() {
    if (!ready()) return;
    const line = (points) => ({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: points.map(([lat, lon]) => [lon, lat]) } });
    const some = (list) => (list.length ? { type: "FeatureCollection", features: list.map(line) } : EMPTY);
    map.getSource("exit").setData(some(open?.way?.line ? [open.way.line] : []));
    map.getSource("strip").setData(some(open?.shield?.ok ? open.shield.strips.map((s) => s.points) : []));
    drawMap();
  }

  function look() {
    if (!ready()) return;
    // the village, the strip and the fire together; the road runs on past the edge
    const points = [[open.village.lat, open.village.lon], [open.fire.lat, open.fire.lon], ...(open.shield?.strips || []).flatMap((x) => x.points)];
    const lats = points.map((p) => p[0]), lons = points.map((p) => p[1]);
    const { top, left, right, bottom } = padding(), room = 60; // clear of the map buttons and with space for the name
    map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], { padding: { top: top + room, left, right: right + room, bottom }, maxZoom: 12.5, duration: reduced ? 0 : 1200 });
  }

  async function compute(move) {
    const mine = ++turn, { fire, village } = open, hours = fire.steps.length;
    const made = Date.parse(state.snap.generated_at), now = Math.max(0, ((state.source === "demo" ? made : Math.max(made, Date.now())) - zero()) / 3600e3);
    const say = (what, more) => { if (mine !== turn) return; Object.assign(open, { state: what }, more); render(); draw(); };
    const nothing = { way: null, shield: null, roads: [], others: 0 };
    open.look ||= move;
    clearTimeout(later);
    later = setTimeout(() => open && compute(false), AGAIN_MS); // the last minute to start comes closer while people read
    if (now >= hours) return say("over", nothing);
    if (move) say("busy", nothing);
    const listed = fire.threats.filter((v) => v.level !== "near").map(({ id, lat, lon, population }) => ({ id, lat, lon, population }));
    const args = { fires: firesAround(fire, state.snap.fires), listed, village: { ...listed.find((v) => v.id === village.id), eta: village.eta_hours }, hours, now };
    // one may fail without the other: the strip needs no roads
    const [out, shield] = (await Promise.allSettled([ask("exits", args), ask("shield", { ...args, tractor: { ...TRACTOR, count: crew } })])).map((r) => {
      if (r.reason) console.error(r.reason);
      return r.value || null;
    });
    if (mine !== turn) return;
    if (!out && !shield) return say("failed", nothing);
    say("ready", { way: out?.way, roads: out?.roads || [], shield, others: (out || shield).others });
    if (open.look) { open.look = false; look(); }
  }

  document.addEventListener("visibilitychange", () => { if (open && !document.hidden) compute(false); }); // the phone was in a pocket

  return {
    hint: () => L().hint,
    /* Open the plan of a village, or close it when it is already open. */
    toggle(fire, village) {
      if (open?.village.id === village.id) return this.close();
      open = { fire, village, state: "busy", roads: [] };
      compute(true);
    },
    close() { if (!open) return; open = null; turn++; clearTimeout(later); render(); draw(); },
    /* The card was drawn again: show the plan at once and bring it up to date; a new pass starts it over. */
    mount(fire) {
      if (!open) return;
      const village = fire.threats.find((v) => v.id === open.village.id);
      if (fire.id !== open.fire.id || !village || village.level === "near") return this.close();
      const fresh = fire.last_seen !== open.fire.last_seen;
      Object.assign(open, { fire, village });
      render();
      compute(fresh);
    },
    /* The map has just loaded: put on it what was worked out before that. */
    redraw() { if (open) { draw(); look(); } },
    zones: (fire) => (open?.shield?.ok && open.shield.zones[fire.id]?.map((c) => ({ ...c, at: new Date(Date.parse(fire.last_seen) + c.hour * 3600e3).toISOString() }))) || null,
    saved: (id) => !!(open?.shield?.ok && open.shield.saved.includes(id)),
    destination: () => (open?.way?.to || null),
    current: () => open?.village.id ?? null,
  };
}
