"""Conversation sessions: server-issued IDs, expiry, capacity, concurrency and the HTTP API that uses them.

Runs without the MuRIL weights (rule NLU, offline weather), against a real in-process server.
"""

import http.client
import json
import re
import secrets
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from weather_nlp.assistant import WeatherAssistant  # noqa: E402
from weather_nlp.nlu.predictor import RuleNLU  # noqa: E402
from weather_nlp.sessions import InvalidSession, SessionExpired, SessionStore, StoreFull  # noqa: E402

ID = re.compile(r"[A-Za-z0-9_-]{43}")


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture(autouse=True)
def _isolated_geocode_cache(tmp_path, monkeypatch):
    monkeypatch.setattr("weather_nlp.tools.weather.CACHE_DIR", tmp_path)


def make_store(clock, ttl=60, capacity=10):
    return SessionStore(lambda: object(), ttl=ttl, capacity=capacity, clock=clock)


# ------------------------------------------------------------------------------------------------ the store


def test_session_ids_are_server_issued_from_a_secure_generator(monkeypatch):
    calls = []
    real = secrets.token_urlsafe
    monkeypatch.setattr(secrets, "token_urlsafe", lambda n: calls.append(n) or real(n))
    store = make_store(Clock(), capacity=2000)
    ids = [store.create()[0] for _ in range(1000)]
    assert calls and set(calls) == {32}  # 256 random bits from the OS CSPRNG
    assert len(set(ids)) == 1000 and all(ID.fullmatch(i) for i in ids)


@pytest.mark.parametrize("sid", [None, "", "abc", "x" * 42, "x" * 44, "a" * 42 + "!", "../" * 15, 12345, "a" * 42 + " "])
def test_malformed_ids_are_rejected_before_lookup(sid):
    store = make_store(Clock())
    with pytest.raises(InvalidSession):
        store.get(sid)


def test_a_client_chosen_id_is_never_adopted():
    store = make_store(Clock())
    chosen = "A" * 43  # well-formed, but the server never issued it
    for _ in range(2):
        with pytest.raises(SessionExpired):
            store.get(chosen)
    assert len(store) == 0


def test_session_expires_after_the_idle_ttl_and_use_extends_it():
    clock = Clock()
    store = make_store(clock, ttl=60)
    sid, session = store.create()
    clock.now += 59
    assert store.get(sid) is session  # used: the idle clock restarts
    clock.now += 59
    assert store.get(sid) is session
    clock.now += 61
    with pytest.raises(SessionExpired):
        store.get(sid)
    assert len(store) == 0


def test_an_expired_conversation_is_replaced_by_a_new_one_not_revived():
    clock = Clock()
    store = SessionStore(lambda: WeatherAssistant(nlu=RuleNLU(), offline=True), ttl=60, clock=clock)
    old, session = store.create()
    session.bot.handle("weather in Chennai tomorrow")
    clock.now += 61
    with pytest.raises(SessionExpired):
        store.get(old)
    new, fresh = store.create()
    assert new != old and fresh.bot.context.state.slots["place"] is None


def test_sweep_drops_expired_idle_sessions_only():
    clock = Clock()
    store = make_store(clock, ttl=60)
    idle_old, _ = store.create()
    busy_old, busy = store.create()
    clock.now += 30
    recent, _ = store.create()
    clock.now += 31
    with busy.lock:  # a request is still running in it: kept until it finishes
        assert store.sweep() == 1
        assert set(store._sessions) == {busy_old, recent}
    assert store.sweep() == 1 and set(store._sessions) == {recent}  # once idle, the expired one goes too


def _alive(store, sid):
    try:
        store.get(sid)
        return True
    except SessionExpired:
        return False


def test_capacity_evicts_the_least_recently_used_idle_session_and_never_a_busy_one():
    clock = Clock()
    store = make_store(clock, capacity=2)
    a, sa = store.create()
    clock.now += 1
    b, _ = store.create()
    clock.now += 1
    store.get(a)  # a is now the most recently used
    clock.now += 1
    c, _ = store.create()  # full: b, the least recently used, goes
    assert len(store) == 2 and _alive(store, a) and _alive(store, c) and not _alive(store, b)
    _, sc = store.create()  # full again: a is older than c... but busy sessions are skipped
    assert len(store) == 2
    held = [s for s in store._sessions.values()]
    for s in held:
        s.lock.acquire()
    try:
        with pytest.raises(StoreFull):
            store.create()
    finally:
        for s in held:
            s.lock.release()


# ------------------------------------------------------------------------------------------------ over HTTP


@pytest.fixture
def server(monkeypatch):
    for name in ("stdout", "stderr"):  # importing the server script re-wraps the console streams
        monkeypatch.setattr(sys, name, getattr(sys, name))
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import serve

    clock = Clock()
    monkeypatch.setattr(serve, "BOT", WeatherAssistant(nlu=RuleNLU(), offline=True))
    store = SessionStore(lambda: serve.BOT.new_conversation(), ttl=60, capacity=50, clock=clock)
    monkeypatch.setattr(serve, "STORE", store)
    httpd = serve.Server(("127.0.0.1", 0), serve.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield {"port": httpd.server_address[1], "store": store, "clock": clock, "serve": serve}
    finally:
        httpd.shutdown()
        httpd.server_close()


def call(srv, method, path, body=None, sid=None):
    conn = http.client.HTTPConnection("127.0.0.1", srv["port"], timeout=30)
    headers = {"Content-Type": "application/json"}
    if sid is not None:
        headers["X-Session-Id"] = sid
    conn.request(method, path, body=json.dumps(body or {}).encode() if method == "POST" else None, headers=headers)
    res = conn.getresponse()
    data = json.loads(res.read() or b"{}")
    out = res.status, data, res.getheader("X-Session-Id")
    conn.close()
    return out


def new_session(srv):
    status, data, _ = call(srv, "POST", "/api/session")
    assert status == 200 and ID.fullmatch(data["session"])
    return data["session"]


def place(data):
    return ((data.get("tool") or {}).get("payload") or {}).get("place", {}).get("canonical")


def test_health_never_creates_or_touches_a_session(server):
    for _ in range(3):
        status, data, issued = call(server, "GET", "/api/health")
        assert status == 200 and data["ok"] and issued is None
    assert len(server["store"]) == 0 and data["sessions"]["active"] == 0 and data["sessions"]["storage"] == "memory"


def test_requests_without_a_session_never_share_a_conversation(server):
    """Old clients that send no ID each get a conversation of their own (and its ID in X-Session-Id)."""
    s1, first, a = call(server, "POST", "/api/ask", {"text": "weather in Chennai tomorrow"})
    s2, second, b = call(server, "POST", "/api/ask", {"text": "and the day after?"})
    assert s1 == s2 == 200 and ID.fullmatch(a) and ID.fullmatch(b) and a != b
    assert place(first) == "Chennai" and place(second) != "Chennai"
    _, cont, again = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=a)
    assert place(cont) == "Chennai" and cont["state"]["slots"]["date"] == {"offset": 2} and again is None


@pytest.mark.parametrize("path", ["/api/cancel", "/api/state"])
def test_conversation_endpoints_require_a_session(server, path):
    status, data, _ = call(server, "POST" if path == "/api/cancel" else "GET", path, {"text": "x"})
    assert status == 400 and data["code"] == "session_required" and len(server["store"]) == 0


def test_malformed_and_unknown_session_ids_are_refused_not_adopted(server):
    status, data, _ = call(server, "POST", "/api/ask", {"text": "weather in Chennai"}, sid="my-own-id")
    assert status == 400 and data["code"] == "invalid_session"
    status, data, _ = call(server, "POST", "/api/ask", {"text": "weather in Chennai"}, sid="B" * 43)
    assert status == 410 and data["code"] == "session_expired"
    assert len(server["store"]) == 0


def test_expired_session_gets_410_and_a_new_session_starts_clean(server):
    sid = new_session(server)
    assert place(call(server, "POST", "/api/ask", {"text": "weather in Chennai tomorrow"}, sid=sid)[1]) == "Chennai"
    server["clock"].now += 61
    status, data, _ = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=sid)
    assert status == 410 and data["code"] == "session_expired"
    fresh = new_session(server)
    status, data, _ = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=fresh)
    assert status == 200 and place(data) != "Chennai"


def test_reset_ends_the_conversation_and_issues_a_new_id(server):
    sid = new_session(server)
    call(server, "POST", "/api/ask", {"text": "weather in Chennai tomorrow"}, sid=sid)
    status, data, _ = call(server, "POST", "/api/reset", sid=sid)
    assert status == 200 and data["ok"] and data["session"] != sid
    assert call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=sid)[0] == 410
    _, after, _ = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=data["session"])
    assert place(after) != "Chennai"


def test_a_refreshed_page_starts_its_own_conversation_and_tabs_stay_apart(server):
    tab1 = new_session(server)
    call(server, "POST", "/api/ask", {"text": "weather in Chennai tomorrow"}, sid=tab1)
    refreshed = new_session(server)  # the page keeps its ID only in memory: a reload asks for a new one
    tab2 = new_session(server)
    call(server, "POST", "/api/ask", {"text": "weather in Delhi today"}, sid=tab2)
    assert place(call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=refreshed)[1]) != "Chennai"
    _, one, _ = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=tab1)
    _, two, _ = call(server, "POST", "/api/ask", {"text": "and the day after?"}, sid=tab2)
    assert (place(one), one["state"]["slots"]["date"]) == ("Chennai", {"offset": 2})
    assert (place(two), two["state"]["slots"]["date"]) == ("Delhi", {"offset": 1})
    _, state, _ = call(server, "GET", "/api/state", sid=tab1)
    assert state["slots"]["place"]["canonical"] == "Chennai"


def test_concurrent_requests_in_one_session_run_one_at_a_time(server, monkeypatch):
    weather = server["serve"].BOT.weather
    fetch = weather._fetch
    active, overlap = [0], [False]
    guard = threading.Lock()

    def slow_fetch(lat, lon):
        with guard:
            active[0] += 1
            overlap[0] |= active[0] > 1
        time.sleep(0.02)
        with guard:
            active[0] -= 1
        return fetch(lat, lon)

    monkeypatch.setattr(weather, "_fetch", slow_fetch)
    sid = new_session(server)
    assert place(call(server, "POST", "/api/ask", {"text": "weather in Chennai tomorrow"}, sid=sid)[1]) == "Chennai"
    texts = ["what about tomorrow?" if i % 2 == 0 else "how about the temperature?" for i in range(16)]
    results = [None] * len(texts)

    def go(i):
        results[i] = call(server, "POST", "/api/ask", {"text": texts[i]}, sid=sid)

    threads = [threading.Thread(target=go, args=(i,)) for i in range(len(texts))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert all(r[0] == 200 and place(r[1]) == "Chennai" for r in results)
    assert not overlap[0]  # never two turns of one conversation at once
    session = server["store"].get(sid)
    assert len(session.bot.context.state.turns) == len(texts) + 1  # no turn lost or interleaved


def test_different_sessions_run_in_parallel_and_stay_isolated(server, monkeypatch):
    weather = server["serve"].BOT.weather
    fetch = weather._fetch

    def slow_for_chennai(lat, lon):
        if abs(lat - 13.08) < 0.2:
            time.sleep(1.5)
        return fetch(lat, lon)

    monkeypatch.setattr(weather, "_fetch", slow_for_chennai)
    a, b = new_session(server), new_session(server)
    done = {}

    def ask(sid, text, key):
        done[key] = (call(server, "POST", "/api/ask", {"text": text}, sid=sid), time.monotonic())

    slow = threading.Thread(target=ask, args=(a, "weather in Chennai tomorrow", "a"))
    slow.start()
    time.sleep(0.2)  # a is now inside its slow weather lookup
    ask(b, "weather in Delhi today", "b")
    slow.join()
    assert done["b"][1] < done["a"][1]  # b was not queued behind a
    assert place(done["a"][0][1]) == "Chennai" and place(done["b"][0][1]) == "Delhi"
    assert server["store"].get(a).bot.context.state.slots["place"]["canonical"] == "Chennai"
    assert server["store"].get(b).bot.context.state.slots["place"]["canonical"] == "Delhi"
