import json

import httpx2 as httpx
import pytest

from steppe_fire_radar import service
from steppe_fire_radar.alerts import check_point, compass
from steppe_fire_radar.bot import MAX_SUBS, Bot, BotStore, TelegramAPI, normalize

CHAT = 1001


class FakeTelegram:
    def __init__(self):
        self.calls = []
        self.updates = []
        self.fail_send = None

    def handler(self, request: httpx.Request) -> httpx.Response:
        method = request.url.path.rsplit("/", 1)[-1]
        body = json.loads(request.content or b"{}")
        self.calls.append((method, body))
        if method == "getUpdates":
            ups, self.updates = self.updates, []
            return httpx.Response(200, json={"ok": True, "result": ups})
        if method == "sendMessage" and self.fail_send:
            return httpx.Response(403, json={"ok": False, "description": self.fail_send})
        return httpx.Response(200, json={"ok": True, "result": True})

    def sent(self):
        return [b for m, b in self.calls if m == "sendMessage"]


@pytest.fixture(scope="module")
def snaps(atlas):
    demo = service.demo_snapshot(atlas)
    live = {**demo, "source": "live"}
    return {"demo": demo, "live": live}


@pytest.fixture
def env(tmp_path, atlas, snaps):
    tg = FakeTelegram()
    api = TelegramAPI("123:TEST", httpx.Client(transport=httpx.MockTransport(tg.handler)))
    current = {"live": None, "demo": snaps["demo"]}
    bot = Bot(api, BotStore(str(tmp_path / "bot.db")), atlas, lambda source: current[source], "https://radar.example")
    return bot, tg, current


def msg(text=None, location=None, lang="ru", chat=CHAT):
    m = {"chat": {"id": chat, "type": "private"}, "from": {"language_code": lang}}
    if text is not None:
        m["text"] = text
    if location:
        m["location"] = location
    return {"message": m}


def tap(data, chat=CHAT):
    return {"callback_query": {"id": "cq1", "data": data, "message": {"chat": {"id": chat}}}}


def test_start_asks_language_then_greets_in_it(env):
    bot, tg, _ = env
    bot.handle(msg("/start"))
    keyboard = tg.sent()[-1]["reply_markup"]["inline_keyboard"][0]
    assert [b["callback_data"] for b in keyboard] == ["lang:kk", "lang:ru", "lang:en"]
    bot.handle(tap("lang:kk"))
    assert "Дала өрті радары" in tg.sent()[-1]["text"]
    assert bot.store.lang(CHAT) == "kk"


def test_unique_village_name_subscribes_directly(env):
    bot, tg, _ = env
    bot.handle(msg("Аягоз"))
    assert "Аягоз" in tg.sent()[-1]["text"]
    (sub,) = bot.store.subs(CHAT)
    assert sub["lat"] == pytest.approx(47.964, abs=0.01)


def test_ambiguous_name_offers_buttons_with_regions(env):
    bot, tg, _ = env
    bot.handle(msg("Карабулак"))
    buttons = [row[0] for row in tg.sent()[-1]["reply_markup"]["inline_keyboard"]]
    assert 2 <= len(buttons) <= 6
    assert all(b["callback_data"].startswith("add:") for b in buttons)
    assert any("область" in b["text"] for b in buttons)
    bot.handle(tap(buttons[0]["callback_data"]))
    assert len(bot.store.subs(CHAT)) == 1


def test_unknown_place(env):
    bot, tg, _ = env
    bot.handle(msg("Атлантида"))
    assert "Не нашёл" in tg.sent()[-1]["text"]


def test_location_pin_duplicate_and_limit(env):
    bot, tg, _ = env
    bot.handle(msg(location={"latitude": 48.1, "longitude": 70.2}))
    bot.handle(msg(location={"latitude": 48.1, "longitude": 70.2}))
    assert "уже в списке" in tg.sent()[-1]["text"]
    for i in range(MAX_SUBS):
        bot.handle(msg(location={"latitude": 49 + i / 10, "longitude": 70.2}))
    assert len(bot.store.subs(CHAT)) == MAX_SUBS
    assert "10 мест" in tg.sent()[-1]["text"]


def test_list_and_remove(env):
    bot, tg, _ = env
    bot.handle(msg("Аягоз"))
    bot.handle(msg("/list"))
    button = tg.sent()[-1]["reply_markup"]["inline_keyboard"][0][0]
    bot.handle(tap(button["callback_data"]))
    assert bot.store.subs(CHAT) == []
    assert "Удалил" in tg.sent()[-1]["text"]


def test_someone_else_cannot_remove_my_place(env):
    bot, _, _ = env
    bot.handle(msg("Аягоз"))
    sub_id = bot.store.subs(CHAT)[0]["id"]
    bot.handle(tap(f"del:{sub_id}", chat=2002))
    assert len(bot.store.subs(CHAT)) == 1


def test_alert_sent_once_and_again_only_when_worse(env, snaps):
    bot, tg, _ = env
    bot.handle(msg("Миалы"))
    assert bot.dispatch(snaps["live"]) == 1
    alert = tg.sent()[-1]["text"]
    assert "Миалы" in alert and "16:50" in alert and "112" in alert
    assert "https://radar.example/?fire=" in alert
    assert bot.dispatch(snaps["live"]) == 0  # nothing new
    sub = bot.store.subs(CHAT)[0]
    fire_id = check_point(snaps["live"], sub["lat"], sub["lon"])[0].fire_id
    bot.store.mark_sent(sub["id"], fire_id, 2)  # pretend we only warned at "watch" level before
    assert bot.dispatch(snaps["live"]) == 1


def test_demo_snapshot_never_triggers_alerts(env, snaps):
    bot, _, _ = env
    bot.handle(msg("Миалы"))
    assert bot.dispatch(snaps["demo"]) == 0


def test_subscribing_inside_an_active_zone_warns_immediately(env, snaps):
    bot, tg, current = env
    current["live"] = snaps["live"]
    bot.handle(msg("Миалы"))
    texts = [s["text"] for s in tg.sent()]
    assert any("Огонь может дойти" in t for t in texts)


def test_blocked_user_is_forgotten(env, snaps):
    bot, tg, _ = env
    bot.handle(msg("Миалы"))
    tg.fail_send = "Forbidden: bot was blocked by the user"
    assert bot.dispatch(snaps["live"]) == 0
    assert bot.store.subs(CHAT) == []


def test_status_and_demo_commands(env, snaps):
    bot, tg, current = env
    bot.handle(msg("/status"))
    assert "Свежих спутниковых данных" in tg.sent()[-1]["text"]
    current["live"] = snaps["live"]
    bot.handle(msg("Миалы"))
    bot.handle(msg("/status"))
    assert "Миалы: пожар" in tg.sent()[-1]["text"]
    bot.handle(msg("/demo"))
    assert "демо" in tg.sent()[-1]["text"].lower() and "source=demo" in tg.sent()[-1]["text"]


def test_stop_deletes_everything(env):
    bot, tg, _ = env
    bot.handle(msg("Аягоз"))
    bot.handle(msg("/stop"))
    assert bot.store.subs(CHAT) == [] and bot.store.lang(CHAT) is None
    assert "Удалил все" in tg.sent()[-1]["text"]


def test_group_chats_are_ignored(env):
    bot, tg, _ = env
    bot.handle({"message": {"chat": {"id": -5, "type": "group"}, "text": "/start"}})
    assert tg.sent() == []


def test_poll_once_advances_offset(env):
    bot, tg, _ = env
    tg.updates = [{"update_id": 41, **msg("/help")}, {"update_id": 42, **msg("/list")}]
    assert bot.poll_once(timeout=0) == 2
    assert bot.store.get_state("offset") == "43"
    bot.poll_once(timeout=0)
    assert [b for m, b in tg.calls if m == "getUpdates"][-1]["offset"] == 43


def test_setup_registers_commands_per_language(env):
    bot, tg, _ = env
    bot.setup()
    langs = [b.get("language_code") for m, b in tg.calls if m == "setMyCommands"]
    assert sorted(lang or "default" for lang in langs) == ["default", "en", "kk"]


def test_normalize_and_compass():
    assert normalize("Ақ-Тоғай  Ёлка") == "ақ тоғай елка"
    assert compass(44, "ru") == "северо-восток"
    assert compass(359, "kk") == "солтүстік"
    assert compass(180, "en") == "south"


def test_russian_grammar_in_alerts():
    from steppe_fire_radar.alerts import side
    from steppe_fire_radar.bot import _hotspots

    assert [_hotspots(n, "ru") for n in (1, 3, 5, 11, 21, 38)] == [
        "1 очаг",
        "3 очага",
        "5 очагов",
        "11 очагов",
        "21 очаг",
        "38 очагов",
    ]
    assert side(225, "ru") == "к юго-западу"
    assert side(225, "kk") == "оңтүстік-батыс жақта"
    assert side(225, "en") == "to the south-west"
