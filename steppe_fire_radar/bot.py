"""Telegram bot: subscribe a village or a pin, get a message when fire is heading there.

Talks to the Bot API directly over HTTPS (long polling), no framework. Only core methods
are used: getUpdates, sendMessage, answerCallbackQuery, setMyCommands.
"""

from __future__ import annotations

import logging
import re
import sqlite3
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from functools import cached_property

import httpx2 as httpx

from .alerts import KZ_TZ, PointStatus, check_point, compass, side
from .places import Atlas, Settlement

log = logging.getLogger("steppe_fire_radar.bot")
MAX_SUBS = 10
LANGS = ("kk", "ru", "en")

TEXT = {
    "ru": {
        "hello": "Радар степных пожаров предупредит, если огонь пойдёт к вашему селу.\n\nНапишите название села или отправьте геопозицию (скрепка → Геопозиция). Можно добавить до 10 мест.",
        "choose_lang": "Тілді таңдаңыз / Выберите язык / Choose a language",
        "ask_place": "Напишите название села или отправьте геопозицию.",
        "not_found": "Не нашёл «{q}». Проверьте название или отправьте геопозицию.",
        "pick": "Какое из этих мест?",
        "added": "Готово: слежу за «{name}». Напишу, если огонь пойдёт сюда.",
        "already": "«{name}» уже в списке.",
        "limit": "Уже 10 мест. Удалите одно через /list.",
        "list_empty": "Пока ни одного места. Напишите название села или отправьте геопозицию.",
        "list": "Слежу за этими местами. Нажмите, чтобы удалить:",
        "removed": "Удалил «{name}».",
        "stopped": "Удалил все ваши места и настройки. Чтобы начать снова, нажмите /start.",
        "status_none": "Сейчас в 50 км от ваших мест пожаров нет.",
        "status_head": "Пожары рядом с вашими местами:",
        "status_line": "{name}: пожар в {d} км {side}, {state}",
        "state_eta": "огонь может дойти к {at}",
        "state_near": "прогноз сюда не доходит, но он близко",
        "state_far": "прогноз сюда не доходит",
        "no_data": "Свежих спутниковых данных пока нет. Попробуйте через несколько минут.",
        "help": "/list — мои места\n/status — что происходит рядом\n/demo — пример оповещения\n/lang — язык\n/stop — удалить всё\n\nЧтобы добавить место, напишите название села или отправьте геопозицию.",
        "alert_eta": "{icon} Огонь может дойти до «{name}» к {at} (через {h} ч после снимка спутника).",
        "alert_near": "Пожар в {d} км от «{name}». Прогноз на 12 часов сюда не доходит, но огонь рядом.",
        "alert_body": "Пожар {region}: {n}, в {d} км {side} от вас. Огонь идёт на {heading}, около {ros} км/ч.",
        "alert_body_still": "Пожар {region}: {n}, в {d} км {side} от вас.",
        "alert_tail": "Карта: {url}\nЕсли видите огонь или дым — звоните 112.",
        "demo_note": "Пример из демо-сценария (пожар выдуман):",
        "pin": "Точка {lat}, {lon}",
        "region_in": "в регионе «{r}»",
        "abroad": "за границей",
    },
    "kk": {
        "hello": "Дала өрті радары өрт ауылыңызға қарай бет алса, ескертеді.\n\nАуылдың атын жазыңыз немесе геолокацияны жіберіңіз (қыстырғыш → Геопозиция). 10 орынға дейін қосуға болады.",
        "choose_lang": "Тілді таңдаңыз / Выберите язык / Choose a language",
        "ask_place": "Ауылдың атын жазыңыз немесе геолокацияны жіберіңіз.",
        "not_found": "«{q}» табылмады. Атын тексеріңіз немесе геолокацияны жіберіңіз.",
        "pick": "Осылардың қайсысы?",
        "added": "Дайын: «{name}» бақылауда. Өрт осында қарай бет алса, жазамын.",
        "already": "«{name}» тізімде бар.",
        "limit": "10 орын толды. /list арқылы біреуін өшіріңіз.",
        "list_empty": "Әзірге бірде-бір орын жоқ. Ауылдың атын жазыңыз немесе геолокацияны жіберіңіз.",
        "list": "Осы орындарды бақылап отырмын. Өшіру үшін басыңыз:",
        "removed": "«{name}» өшірілді.",
        "stopped": "Барлық орындарыңыз бен баптауларыңыз өшірілді. Қайта бастау үшін /start басыңыз.",
        "status_none": "Қазір орындарыңыздан 50 км ішінде өрт жоқ.",
        "status_head": "Орындарыңыздың маңындағы өрттер:",
        "status_line": "{name}: өрт {d} км жерде, {side}, {state}",
        "state_eta": "өрт {at} дейін жетуі мүмкін",
        "state_near": "болжам мұнда жетпейді, бірақ өрт жақын",
        "state_far": "болжам мұнда жетпейді",
        "no_data": "Спутниктің жаңа деректері әлі жоқ. Бірнеше минуттан кейін қайталаңыз.",
        "help": "/list — менің орындарым\n/status — маңайда не болып жатыр\n/demo — ескерту үлгісі\n/lang — тіл\n/stop — бәрін өшіру\n\nОрын қосу үшін ауылдың атын жазыңыз немесе геолокацияны жіберіңіз.",
        "alert_eta": "{icon} Өрт «{name}» ауылына {at} дейін жетуі мүмкін (спутник суретінен {h} сағаттан кейін).",
        "alert_near": "Өрт «{name}» жерінен {d} км қашықтықта. 12 сағаттық болжам мұнда жетпейді, бірақ өрт жақын.",
        "alert_body": "Өрт {region}: {n}, сізден {d} км, {side}. Өрт {heading} жаққа қарай, шамамен {ros} км/сағ жылдамдықпен жүріп барады.",
        "alert_body_still": "Өрт {region}: {n}, сізден {d} км, {side}.",
        "alert_tail": "Карта: {url}\nӨрт не түтін көрсеңіз — 112-ге қоңырау шалыңыз.",
        "demo_note": "Демо-сценарийден мысал (өрт ойдан алынған):",
        "pin": "Нүкте {lat}, {lon}",
        "region_in": "«{r}» аймағында",
        "abroad": "шекарадан тыс",
    },
    "en": {
        "hello": "Steppe Fire Radar will warn you if fire heads for your village.\n\nType a village name or send your location (paperclip → Location). You can add up to 10 places.",
        "choose_lang": "Тілді таңдаңыз / Выберите язык / Choose a language",
        "ask_place": "Type a village name or send a location.",
        "not_found": "Could not find “{q}”. Check the spelling or send a location.",
        "pick": "Which of these places?",
        "added": "Done: watching “{name}”. I will message you if fire heads this way.",
        "already": "“{name}” is already on your list.",
        "limit": "You already have 10 places. Remove one with /list.",
        "list_empty": "No places yet. Type a village name or send a location.",
        "list": "Watching these places. Tap one to remove it:",
        "removed": "Removed “{name}”.",
        "stopped": "Deleted all your places and settings. Tap /start to begin again.",
        "status_none": "There are no fires within 50 km of your places right now.",
        "status_head": "Fires near your places:",
        "status_line": "{name}: fire {d} km {side}, {state}",
        "state_eta": "it may arrive by {at}",
        "state_near": "the forecast does not reach here, but it is close",
        "state_far": "the forecast does not reach here",
        "no_data": "No fresh satellite data yet. Try again in a few minutes.",
        "help": "/list — my places\n/status — what is happening nearby\n/demo — a sample alert\n/lang — language\n/stop — delete everything\n\nTo add a place, type a village name or send a location.",
        "alert_eta": "{icon} Fire may reach “{name}” by {at} ({h} h after the satellite pass).",
        "alert_near": "Fire {d} km from “{name}”. The 12-hour forecast does not reach it, but the fire is close.",
        "alert_body": "Fire {region}: {n}, {d} km {side} of you. It is moving {heading} at about {ros} km/h.",
        "alert_body_still": "Fire {region}: {n}, {d} km {side} of you.",
        "alert_tail": "Map: {url}\nIf you see fire or smoke, call 112.",
        "demo_note": "A sample from the demo scenario (the fire is made up):",
        "pin": "Pin {lat}, {lon}",
        "region_in": "in {r}",
        "abroad": "across the border",
    },
}
ICON = {"critical": "🔴", "high": "🟠", "watch": "🟡", "later": "⚪"}
COMMANDS = {
    "ru": [
        ("list", "Мои места"),
        ("status", "Что рядом"),
        ("demo", "Пример оповещения"),
        ("lang", "Язык"),
        ("stop", "Удалить всё"),
    ],
    "kk": [
        ("list", "Менің орындарым"),
        ("status", "Маңайда не бар"),
        ("demo", "Ескерту үлгісі"),
        ("lang", "Тіл"),
        ("stop", "Бәрін өшіру"),
    ],
    "en": [
        ("list", "My places"),
        ("status", "What is nearby"),
        ("demo", "Sample alert"),
        ("lang", "Language"),
        ("stop", "Delete everything"),
    ],
}


def normalize(text: str) -> str:
    text = text.lower().replace("ё", "е").replace("’", "").replace("'", "")
    return re.sub(r"[\s\-]+", " ", text).strip()


class BotStore:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()
        with self._db() as db:
            db.executescript(
                """
                create table if not exists chats (chat_id integer primary key, lang text not null default 'ru');
                create table if not exists subs (
                    id integer primary key, chat_id integer not null, name text not null,
                    lat real not null, lon real not null, settlement_id text, created_at text not null);
                create unique index if not exists subs_place on subs (chat_id, round(lat, 3), round(lon, 3));
                create table if not exists sent (
                    sub_id integer not null, fire_id text not null, level_rank integer not null, sent_at text not null,
                    primary key (sub_id, fire_id));
                create table if not exists bot_state (key text primary key, value text not null);
                """
            )

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def lang(self, chat_id: int) -> str | None:
        with self._db() as db:
            row = db.execute("select lang from chats where chat_id = ?", (chat_id,)).fetchone()
        return row[0] if row else None

    def set_lang(self, chat_id: int, lang: str) -> None:
        with self._lock, self._db() as db:
            db.execute(
                "insert into chats (chat_id, lang) values (?, ?) on conflict(chat_id) do update set lang = excluded.lang",
                (chat_id, lang),
            )

    def subs(self, chat_id: int | None = None) -> list[dict]:
        q = "select id, chat_id, name, lat, lon from subs"
        args: tuple = ()
        if chat_id is not None:
            q += " where chat_id = ?"
            args = (chat_id,)
        with self._db() as db:
            rows = db.execute(q + " order by id", args).fetchall()
        return [dict(zip(("id", "chat_id", "name", "lat", "lon"), r, strict=True)) for r in rows]

    def add_sub(self, chat_id: int, name: str, lat: float, lon: float, settlement_id: str | None) -> str:
        with self._lock, self._db() as db:
            count = db.execute("select count(*) from subs where chat_id = ?", (chat_id,)).fetchone()[0]
            if count >= MAX_SUBS:
                return "limit"
            try:
                db.execute(
                    "insert into subs (chat_id, name, lat, lon, settlement_id, created_at) values (?, ?, ?, ?, ?, ?)",
                    (chat_id, name, lat, lon, settlement_id, datetime.now(UTC).isoformat()),
                )
            except sqlite3.IntegrityError:
                return "already"
        return "added"

    def remove_sub(self, chat_id: int, sub_id: int) -> str | None:
        with self._lock, self._db() as db:
            row = db.execute("select name from subs where id = ? and chat_id = ?", (sub_id, chat_id)).fetchone()
            if not row:
                return None
            db.execute("delete from subs where id = ?", (sub_id,))
            db.execute("delete from sent where sub_id = ?", (sub_id,))
        return row[0]

    def forget(self, chat_id: int) -> None:
        with self._lock, self._db() as db:
            db.execute("delete from sent where sub_id in (select id from subs where chat_id = ?)", (chat_id,))
            db.execute("delete from subs where chat_id = ?", (chat_id,))
            db.execute("delete from chats where chat_id = ?", (chat_id,))

    def last_rank(self, sub_id: int, fire_id: str) -> int | None:
        with self._db() as db:
            row = db.execute(
                "select level_rank from sent where sub_id = ? and fire_id = ?", (sub_id, fire_id)
            ).fetchone()
        return row[0] if row else None

    def mark_sent(self, sub_id: int, fire_id: str, rank: int) -> None:
        with self._lock, self._db() as db:
            db.execute(
                "insert into sent (sub_id, fire_id, level_rank, sent_at) values (?, ?, ?, ?) "
                "on conflict(sub_id, fire_id) do update set level_rank = excluded.level_rank, sent_at = excluded.sent_at",
                (sub_id, fire_id, rank, datetime.now(UTC).isoformat()),
            )

    def get_state(self, key: str, default: str = "") -> str:
        with self._db() as db:
            row = db.execute("select value from bot_state where key = ?", (key,)).fetchone()
        return row[0] if row else default

    def set_state(self, key: str, value: str) -> None:
        with self._lock, self._db() as db:
            db.execute(
                "insert into bot_state (key, value) values (?, ?) on conflict(key) do update set value = excluded.value",
                (key, value),
            )


class TelegramError(RuntimeError):
    pass


class TelegramAPI:
    def __init__(
        self, token: str, client: httpx.Client | None = None, base_url: str = "https://api.telegram.org"
    ) -> None:
        # base_url can point at a self-hosted telegram-bot-api server
        self.base = f"{base_url.rstrip('/')}/bot{token}/"
        self.client = client or httpx.Client(timeout=httpx.Timeout(70, connect=15))

    def call(self, method: str, **params):
        r = self.client.post(self.base + method, json={k: v for k, v in params.items() if v is not None})
        try:
            data = r.json()
        except ValueError as exc:
            raise TelegramError(f"{method}: HTTP {r.status_code}") from exc
        if not data.get("ok"):
            raise TelegramError(f"{method}: {data.get('description', r.status_code)}")
        return data["result"]


class Bot:
    def __init__(
        self,
        api: TelegramAPI,
        store: BotStore,
        atlas: Atlas,
        latest: Callable[[str], dict | None],
        map_url: str = "http://127.0.0.1:8000",
    ) -> None:
        self.api = api
        self.store = store
        self.atlas = atlas
        self.latest = latest
        self.map_url = map_url.rstrip("/")
        self._stop = threading.Event()

    # ---------- helpers ----------
    def t(self, chat_id: int) -> dict:
        return TEXT[self.store.lang(chat_id) or "ru"]

    def lang(self, chat_id: int) -> str:
        return self.store.lang(chat_id) or "ru"

    def send(self, chat_id: int, text: str, keyboard: list | None = None) -> None:
        markup = {"inline_keyboard": keyboard} if keyboard else None
        self.api.call(
            "sendMessage", chat_id=chat_id, text=text, reply_markup=markup, link_preview_options={"is_disabled": True}
        )

    def place_name(self, s: Settlement, lang: str) -> str:
        return {"kk": s.name_kk, "ru": s.name_ru}.get(lang) or s.name

    def region_name(self, region: dict | None, lang: str) -> str:
        if not region:
            return ""
        return region.get(f"name_{lang}") or region.get("name_en") or ""

    @cached_property
    def _names(self) -> list[tuple[Settlement, set[str]]]:
        return [(s, {normalize(s.name), normalize(s.name_kk), normalize(s.name_ru)}) for s in self.atlas.settlements]

    def search(self, query: str, limit: int = 6) -> list[Settlement]:
        q = normalize(query)
        if len(q) < 2:
            return []
        exact, prefix, inside = [], [], []
        for s, names in self._names:
            if q in names:
                exact.append(s)
            elif any(n.startswith(q) for n in names):
                prefix.append(s)
            elif len(q) >= 4 and any(q in n for n in names):
                inside.append(s)
        ranked = []
        for group in (exact, prefix, inside):
            ranked += sorted(group, key=lambda s: -s.population)
        return ranked[:limit]

    # ---------- updates ----------
    def handle(self, update: dict) -> None:
        if "callback_query" in update:
            return self._callback(update["callback_query"])
        msg = update.get("message")
        if not msg or msg.get("chat", {}).get("type") != "private":
            return None
        chat_id = msg["chat"]["id"]
        if "location" in msg:
            return self._location(chat_id, msg["location"])
        text = (msg.get("text") or "").strip()
        if not text:
            return None
        if self.store.lang(chat_id) is None and not text.startswith("/lang"):
            hint = (msg.get("from") or {}).get("language_code", "")
            self.store.set_lang(chat_id, "kk" if hint.startswith("kk") else "en" if hint.startswith("en") else "ru")
            if text.startswith("/start"):
                return self._ask_lang(chat_id)
        command = text.split()[0].split("@")[0].lower() if text.startswith("/") else None
        if command == "/start":
            return self._ask_lang(chat_id)
        if command == "/lang":
            return self._ask_lang(chat_id)
        if command == "/help":
            return self.send(chat_id, self.t(chat_id)["help"])
        if command == "/list":
            return self._list(chat_id)
        if command == "/status":
            return self._status(chat_id)
        if command == "/demo":
            return self._demo(chat_id)
        if command == "/stop":
            text_after = self.t(chat_id)["stopped"]
            self.store.forget(chat_id)
            return self.send(chat_id, text_after)
        if command:
            return self.send(chat_id, self.t(chat_id)["help"])
        return self._find(chat_id, text)

    def _ask_lang(self, chat_id: int) -> None:
        keyboard = [
            [
                {"text": "Қазақша", "callback_data": "lang:kk"},
                {"text": "Русский", "callback_data": "lang:ru"},
                {"text": "English", "callback_data": "lang:en"},
            ]
        ]
        self.send(chat_id, TEXT["ru"]["choose_lang"], keyboard)

    def _callback(self, cq: dict) -> None:
        chat_id = cq["message"]["chat"]["id"]
        data = cq.get("data", "")
        self.api.call("answerCallbackQuery", callback_query_id=cq["id"])
        kind, _, value = data.partition(":")
        if kind == "lang" and value in LANGS:
            self.store.set_lang(chat_id, value)
            self.send(chat_id, TEXT[value]["hello"])
        elif kind == "add":
            s = next((x for x in self.atlas.settlements if x.id == value), None)
            if s:
                self._subscribe(chat_id, self.place_name(s, self.lang(chat_id)), s.lat, s.lon, s.id)
        elif kind == "del" and value.isdigit():
            name = self.store.remove_sub(chat_id, int(value))
            if name:
                self.send(chat_id, self.t(chat_id)["removed"].format(name=name))

    def _location(self, chat_id: int, loc: dict) -> None:
        lat, lon = float(loc["latitude"]), float(loc["longitude"])
        if self.store.lang(chat_id) is None:
            self.store.set_lang(chat_id, "ru")
        name = self.t(chat_id)["pin"].format(lat=f"{lat:.3f}", lon=f"{lon:.3f}")
        self._subscribe(chat_id, name, lat, lon, None)

    def _find(self, chat_id: int, text: str) -> None:
        T = self.t(chat_id)
        found = self.search(text)
        if not found:
            return self.send(chat_id, T["not_found"].format(q=text[:60]))
        lang = self.lang(chat_id)
        if len(found) == 1:
            s = found[0]
            return self._subscribe(chat_id, self.place_name(s, lang), s.lat, s.lon, s.id)
        keyboard = []
        for s in found:
            region = self.atlas.region_of(s.lat, s.lon)
            label = self.place_name(s, lang) + (f", {self.region_name(region, lang)}" if region else "")
            keyboard.append([{"text": label[:60], "callback_data": f"add:{s.id}"}])
        self.send(chat_id, T["pick"], keyboard)

    def _subscribe(self, chat_id: int, name: str, lat: float, lon: float, settlement_id: str | None) -> None:
        T = self.t(chat_id)
        result = self.store.add_sub(chat_id, name, lat, lon, settlement_id)
        self.send(chat_id, T[result].format(name=name))
        if result == "added":
            # tell right away if something is already heading there
            snap = self.latest("live")
            if snap:
                sub = next(s for s in reversed(self.store.subs(chat_id)) if s["name"] == name)
                self.alert_sub(sub, snap)

    def _list(self, chat_id: int) -> None:
        T = self.t(chat_id)
        subs = self.store.subs(chat_id)
        if not subs:
            return self.send(chat_id, T["list_empty"])
        keyboard = [[{"text": f"✕ {s['name']}"[:60], "callback_data": f"del:{s['id']}"}] for s in subs]
        self.send(chat_id, T["list"], keyboard)

    def _status(self, chat_id: int) -> None:
        T = self.t(chat_id)
        lang = self.lang(chat_id)
        snap = self.latest("live")
        if snap is None:
            return self.send(chat_id, T["no_data"])
        subs = self.store.subs(chat_id)
        if not subs:
            return self.send(chat_id, T["list_empty"])
        lines = []
        for sub in subs:
            for st in check_point(snap, sub["lat"], sub["lon"])[:2]:
                state = (
                    T["state_eta"].format(at=_clock(st.eta_at))
                    if st.eta_at
                    else T["state_near"]
                    if st.level == "near"
                    else T["state_far"]
                )
                where = side(st.bearing_from_point, lang)
                lines.append(
                    T["status_line"].format(name=sub["name"], d=_num(st.distance_km, lang), side=where, state=state)
                )
        self.send(chat_id, (T["status_head"] + "\n\n" + "\n".join(lines)) if lines else T["status_none"])

    def _demo(self, chat_id: int) -> None:
        snap = self.latest("demo")
        if snap is None:
            return self.send(chat_id, self.t(chat_id)["no_data"])
        fire = snap["fires"][0]
        village = fire["threats"][0]
        st = check_point(snap, village["lat"], village["lon"])[0]
        lang = self.lang(chat_id)
        name = village.get(f"name_{lang}") or village["name"]
        self.send(chat_id, self.t(chat_id)["demo_note"] + "\n\n" + self.render_alert(lang, name, st, source="demo"))

    # ---------- alerts ----------
    def render_alert(self, lang: str, name: str, st: PointStatus, source: str = "live") -> str:
        T = TEXT[lang]
        d = _num(st.distance_km, lang)
        if st.eta_at:
            head = T["alert_eta"].format(icon=ICON[st.level], name=name, at=_clock(st.eta_at), h=st.eta_hours)
        else:
            head = T["alert_near"].format(name=name, d=d)
        region = self.region_name(st.region, lang)
        region_txt = T["region_in"].format(r=region) if region else T["abroad"]
        where = side(st.bearing_from_point, lang)
        n = _hotspots(st.hotspots, lang)
        if st.spread_bearing is not None and st.ros_kmh:
            body = T["alert_body"].format(
                region=region_txt,
                n=n,
                side=where,
                d=d,
                heading=compass(st.spread_bearing, lang),
                ros=_num(st.ros_kmh, lang),
            )
        else:
            body = T["alert_body_still"].format(region=region_txt, n=n, side=where, d=d)
        demo = "&source=demo" if source == "demo" else ""
        url = f"{self.map_url}/?fire={st.fire_id}{demo}&lang={lang}"
        return f"{head}\n\n{body}\n\n{T['alert_tail'].format(url=url)}"

    def alert_sub(self, sub: dict, snap: dict) -> int:
        sent = 0
        lang = self.lang(sub["chat_id"])
        for st in check_point(snap, sub["lat"], sub["lon"]):
            if st.level == "far":
                continue
            before = self.store.last_rank(sub["id"], st.fire_id)
            if before is not None and before <= st.rank:
                continue  # already told about this fire at this level or a worse one
            try:
                self.send(sub["chat_id"], self.render_alert(lang, sub["name"], st))
            except TelegramError as exc:
                log.warning("alert to %s failed: %s", sub["chat_id"], exc)
                if "blocked" in str(exc) or "chat not found" in str(exc):
                    self.store.forget(sub["chat_id"])
                return sent
            self.store.mark_sent(sub["id"], st.fire_id, st.rank)
            sent += 1
        return sent

    def dispatch(self, snap: dict) -> int:
        """Send alerts for a fresh live snapshot. Returns the number of messages sent."""
        if snap.get("source") != "live":
            return 0
        return sum(self.alert_sub(sub, snap) for sub in self.store.subs())

    # ---------- polling ----------
    def setup(self) -> None:
        for lang, cmds in COMMANDS.items():
            self.api.call(
                "setMyCommands",
                commands=[{"command": c, "description": d} for c, d in cmds],
                language_code=None if lang == "ru" else lang,
            )

    def poll_once(self, timeout: int = 30) -> int:
        offset = int(self.store.get_state("offset", "0")) or None
        updates = self.api.call(
            "getUpdates", offset=offset, timeout=timeout, allowed_updates=["message", "callback_query"]
        )
        for update in updates:
            try:
                self.handle(update)
            except Exception:
                log.exception("update %s failed", update.get("update_id"))
            self.store.set_state("offset", str(update["update_id"] + 1))
        return len(updates)

    def run_forever(self) -> None:
        try:
            self.setup()
        except (TelegramError, httpx.HTTPError):
            log.exception("setMyCommands failed")
        while not self._stop.is_set():
            try:
                self.poll_once()
            except (TelegramError, httpx.HTTPError):
                log.exception("getUpdates failed")
                time.sleep(5)

    def stop(self) -> None:
        self._stop.set()


def _clock(dt: datetime) -> str:
    return dt.astimezone(KZ_TZ).strftime("%H:%M")


def _hotspots(n: int, lang: str) -> str:
    if lang == "kk":
        return f"{n} ошақ"
    if lang == "en":
        return f"{n} hotspot" + ("" if n == 1 else "s")
    tail = n % 100
    word = "очагов" if 10 < tail < 20 else {1: "очаг", 2: "очага", 3: "очага", 4: "очага"}.get(n % 10, "очагов")
    return f"{n} {word}"


def _num(v: float, lang: str) -> str:
    text = f"{v:.1f}".rstrip("0").rstrip(".")
    return text if lang == "en" else text.replace(".", ",")
