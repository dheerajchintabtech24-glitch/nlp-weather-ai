"""Server-issued conversation sessions: one dialogue state per browser tab, nothing shared.

* IDs come only from the server: ``secrets.token_urlsafe(32)`` (256 random bits). A client cannot choose one
  (an unknown ID is never adopted), so session fixation is not possible; a malformed ID is rejected before lookup.
* A session expires after ``ttl`` seconds without a request. Expired sessions are dropped on access and by
  ``sweep()``; the store never holds more than ``capacity`` sessions (when full, the least recently used idle
  session is evicted; if every session is busy, creation fails with ``StoreFull``).
* Each session has its own lock, so two requests of one conversation run one after the other while other
  conversations run in parallel.

Storage is process memory: it is bounded and lost on restart, so it is a development-grade store, not a
durable one. A restart answers old IDs with ``SessionExpired`` and the page starts a new conversation.
"""

import re
import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field

_ID = re.compile(r"[A-Za-z0-9_-]{43}")  # secrets.token_urlsafe(32)


class SessionError(Exception):
    status, code = 400, "session_error"

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class SessionRequired(SessionError):
    status, code = 400, "session_required"


class InvalidSession(SessionError):
    status, code = 400, "invalid_session"


class SessionExpired(SessionError):
    status, code = 410, "session_expired"


class StoreFull(SessionError):
    status, code = 503, "server_busy"


@dataclass
class Session:
    bot: object  # this conversation's assistant (shares the loaded models, owns its dialogue state)
    last_used: float
    lock: threading.Lock = field(default_factory=threading.Lock)
    cancelled: set = field(default_factory=set)  # texts whose answer the user stopped


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


class SessionStore:
    def __init__(self, make_bot, ttl: float = 1800, capacity: int = 500, clock=time.monotonic):
        if ttl <= 0 or capacity <= 0:
            raise ValueError("ttl and capacity must be positive")
        self.make_bot, self.ttl, self.capacity, self.clock = make_bot, ttl, capacity, clock
        self._sessions: "OrderedDict[str, Session]" = OrderedDict()  # least recently used first
        self._lock = threading.Lock()

    def __len__(self):
        with self._lock:
            return len(self._sessions)

    def create(self):
        """A new, empty conversation: (id, session)."""
        bot = self.make_bot()  # outside the store lock: building it must not hold up other requests
        with self._lock:
            now = self.clock()
            self._sweep(now)
            while len(self._sessions) >= self.capacity:
                idle = next((sid for sid, s in self._sessions.items() if not s.lock.locked()), None)
                if idle is None:
                    raise StoreFull("too many conversations are in progress; try again shortly")
                del self._sessions[idle]  # least recently used idle conversation
            sid = new_session_id()
            while sid in self._sessions:  # 256-bit collisions do not happen, but never hand out a live ID twice
                sid = new_session_id()
            session = Session(bot, now)
            self._sessions[sid] = session
            return sid, session

    def get(self, sid) -> Session:
        if not isinstance(sid, str) or not _ID.fullmatch(sid):
            raise InvalidSession("malformed session id")
        with self._lock:
            now = self.clock()
            session = self._sessions.get(sid)
            if session is not None and now - session.last_used > self.ttl and not session.lock.locked():
                del self._sessions[sid]
                session = None
            if session is None:
                raise SessionExpired("this conversation has expired or does not exist; start a new one")
            session.last_used = now
            self._sessions.move_to_end(sid)
            return session

    def drop(self, sid) -> bool:
        with self._lock:
            return self._sessions.pop(sid, None) is not None

    def sweep(self) -> int:
        """Drop every expired, idle session; returns how many."""
        with self._lock:
            return self._sweep(self.clock())

    def _sweep(self, now) -> int:
        old = [sid for sid, s in self._sessions.items() if now - s.last_used > self.ttl and not s.lock.locked()]
        for sid in old:
            del self._sessions[sid]
        return len(old)
