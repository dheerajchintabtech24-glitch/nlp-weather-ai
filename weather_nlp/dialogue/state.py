"""Language-independent conversation state with cross-lingual slot carry-over.

The state holds only symbols: a shared intent label and canonical slot values (place = canonical
English key, date = day offset / range, descriptor = attribute code). Nothing in it depends on the
language or dialect of the turn that produced it, so an elliptical Tamil follow-up can inherit what
a Hindi turn established.
"""

import copy
from dataclasses import dataclass, field

from ..config import WEATHER_INTENT
from ..knowledge import canonical_lexicon
from ..preprocessing import fold, tokenize
from .canonicalize import CONTEXT, HOME, SLOT_KEYS

# Words that may sit next to a place reference without adding content ("मेरे शहर में?", "in my city?").
_POSTPOSITIONS = {fold(w) for w in "में मे का की के पर भी तो mein me ka ki ke bhi in at for of the too also தான்".split()}


def _day_after(date, days):
    """'The day after' counts from the date the conversation was on (today when it had none)."""
    date = date or {}
    if "weekday" in date:
        return {"weekday": (date["weekday"] + days) % 7}
    if date.get("weekend"):
        return {"weekday": (6 + days) % 7}  # the day after the weekend is Monday
    if "range" in date:
        return {"offset": date["range"][1] + days}
    return {"offset": date.get("offset", 0) + days}


@dataclass
class Turn:
    text: str
    lang: str
    dialect: str
    nlu_intent: str
    nlu_conf: float
    mode: str
    intent: str
    slots: dict


@dataclass
class DialogueState:
    intent: str = None
    slots: dict = field(default_factory=lambda: dict.fromkeys(SLOT_KEYS))
    turns: list = field(default_factory=list)

    def snapshot(self):
        return {"intent": self.intent, "slots": copy.deepcopy(self.slots)}


class ContextManager:
    def __init__(self, followup_conf: float = 0.7, short_len: int = 4, short_conf: float = 0.9, carry_over: bool = True):
        """
        followup_conf: below this intent confidence, a turn that carries slots is read as a follow-up.
        short_len / short_conf: turns of at most ``short_len`` tokens that carry slots are elliptical
            unless the NLU is at least ``short_conf`` sure of a different intent ("remind me tomorrow").
        carry_over: disable to get the no-context baseline used in evaluation.
        """
        self.followup_conf = followup_conf
        self.short_len = short_len
        self.short_conf = short_conf
        self.carry_over = carry_over
        self.lex = canonical_lexicon()
        self.reset()

    def reset(self):
        self.state = DialogueState()
        self.last_weather_slots = dict.fromkeys(SLOT_KEYS)
        self.resolved_place = None
        self.origin = None
        self._origin_undo = []

    @staticmethod
    def _resolved(place) -> bool:
        """A place the gazetteer or geocoder actually named. A bare surface is not enough."""
        return bool(place) and bool(place.get("canonical"))

    @classmethod
    def _is_city(cls, place) -> bool:
        """A named place, not a reference ('home', 'my city') still waiting to be resolved."""
        return cls._resolved(place) and place["canonical"] not in (HOME, CONTEXT)

    def undo_last(self, text=None) -> bool:
        """Drop the last turn if it matches `text` (or is the only candidate) and restore slots."""
        if not self.state.turns:
            return False
        if text is not None and self.state.turns[-1].text != text:
            return False
        self.state.turns.pop()
        prev_origin = self._origin_undo.pop() if self._origin_undo else None
        self.origin = prev_origin
        if not self.state.turns:
            self.state = DialogueState()
            self.last_weather_slots = dict.fromkeys(SLOT_KEYS)
            self.resolved_place = None
            return True
        last = self.state.turns[-1]
        self.state.intent = last.intent
        self.state.slots = copy.deepcopy(last.slots)
        self.last_weather_slots = dict.fromkeys(SLOT_KEYS)
        self.resolved_place = None
        for turn in reversed(self.state.turns):
            if turn.intent == WEATHER_INTENT:
                self.last_weather_slots = copy.deepcopy(turn.slots)
                if self._resolved(turn.slots.get("place")):
                    self.resolved_place = copy.deepcopy(turn.slots["place"])
                break
        return True

    @staticmethod
    def _only_reference(tokens, place) -> bool:
        """The turn is a reference to the conversation's city and nothing else but a postposition."""
        if (place or {}).get("canonical") != CONTEXT:
            return False
        rest = [fold(t) for t in tokens]
        for t in tokenize(place.get("surface") or ""):
            if fold(t) in rest:
                rest.remove(fold(t))
        return all(t in _POSTPOSITIONS for t in rest)

    def _has_marker(self, tokens):
        return any(a <= 1 for a, _, _, _ in self.lex.followup.find(tokens)) or any(
            t.startswith("பற்றி") for t in tokens
        )

    def update(self, text, tokens, lang, nlu, frame, dialect="standard"):
        new = {k: frame.get(k) for k in SLOT_KEYS if frame.get(k) is not None}
        prev = self.state.intent if self.carry_over else None
        # A misread turn ("And the day after?" -> datetime_query) does not end the weather conversation:
        # once there has been a weather turn, follow-ups continue it, not the intent the NLU guessed last.
        if prev and any(t.intent == WEATHER_INTENT for t in self.state.turns):
            prev = WEATHER_INTENT
        # "The day after", or a turn that is only "मेरे शहर में?" / "நம்ம ஊர்ல?", means something only relative to
        # an earlier turn, so it marks a follow-up too.
        marker = self._has_marker(tokens) or "after" in (new.get("date") or {}) or self._only_reference(tokens, new.get("place"))
        # A reference to the conversation's city adds nothing new, so on its own it does not make
        # "वहाँ कौन है?" or "is anyone there?" a weather follow-up.
        informative = {k: v for k, v in new.items() if not (k == "place" and v.get("canonical") == CONTEXT)}

        if prev and nlu["intent"] == prev:
            mode = "continue"
        elif prev and (
            marker  # "and ...", "what about ...", "और ...", "அப்போ ...": a follow-up even with no slot the canonicaliser read
            or (informative and nlu["intent_conf"] < self.followup_conf)
            or (informative and len(tokens) <= self.short_len and nlu["intent_conf"] < self.short_conf)
        ):
            mode = "followup"
        else:
            mode = "new"

        if mode in ("continue", "followup"):
            intent = prev
            before = self.last_weather_slots if prev == WEATHER_INTENT else self.state.slots
        else:
            intent = nlu["intent"]
            before = dict.fromkeys(SLOT_KEYS)
        slots = copy.deepcopy(before)
        slots.update(new)
        if "after" in (slots.get("date") or {}):
            slots["date"] = _day_after(before.get("date"), slots["date"]["after"])
        if (slots.get("place") or {}).get("canonical") == CONTEXT:
            # "my city", "वहाँ", "நம்ம ஊர்ல": the city this conversation is on. With none yet, a reference the NLU
            # tagged as the place is the user's own place, like "home"; one only spotted in the sentence ("get the
            # forecast here") leaves the place as it was. Either way the assistant then uses the browser location
            # or asks which city.
            city = before.get("place") if self._is_city(before.get("place")) else self.resolved_place
            if self._is_city(city):
                slots["place"] = copy.deepcopy(city)
            elif (frame.get("_sources") or {}).get("place") == "nlu":
                slots["place"] = {**slots["place"], "canonical": HOME}
            else:
                slots["place"] = copy.deepcopy(before.get("place"))

        self.state.intent, self.state.slots = intent, slots
        if intent == WEATHER_INTENT:
            self.last_weather_slots = copy.deepcopy(slots)
        self.state.turns.append(Turn(text, lang, dialect, nlu["intent"], nlu["intent_conf"], mode, intent, copy.deepcopy(slots)))
        return self.state.snapshot(), mode

    def remember_place(self, place: dict):
        """Remember a city the weather service actually resolved, so 'there' follows that city."""
        if not self._resolved(place):
            return
        rec = {
            "canonical": place.get("canonical"),
            "surface": place.get("surface") or place.get("canonical"),
            "lat": place.get("lat"),
            "lon": place.get("lon"),
            "names": copy.deepcopy(place.get("names")),
        }
        self.resolved_place = rec
        self.state.slots["place"] = copy.deepcopy(rec)
        self.last_weather_slots["place"] = copy.deepcopy(rec)
        if self.state.turns:
            self.state.turns[-1].slots["place"] = copy.deepcopy(rec)

    def drop_failed_place(self):
        """A place the weather service could not find must not be what the next 'there' means."""
        keep = copy.deepcopy(self.resolved_place) if self._resolved(self.resolved_place) else None
        self.state.slots["place"] = copy.deepcopy(keep)
        self.last_weather_slots["place"] = copy.deepcopy(keep)
        if self.state.turns:
            self.state.turns[-1].slots["place"] = copy.deepcopy(keep)
