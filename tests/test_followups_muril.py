"""Multi-turn follow-ups (en / hi / ta, dialects, romanised and code-mixed input).

Unit tests for canonicalisation and language ID run everywhere. Conversation tests go through the
deployed MuRIL model and are skipped (with a reason) when its git-ignored weights are absent. No
conversation may answer for Bengaluru unless the user named it.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RETRAINED = ROOT / "models" / "nlu" / "muril_dialect_retrained"
requires_muril = pytest.mark.skipif(
    not (_RETRAINED / "encoder" / "model.safetensors").exists(), reason="retrained MuRIL weights not present (gitignored)"
)

from weather_nlp.assistant import WeatherAssistant  # noqa: E402
from weather_nlp.config import MODELS_DIR  # noqa: E402
from weather_nlp.dialogue import Canonicalizer, ContextManager  # noqa: E402
from weather_nlp.dialogue.canonicalize import CONTEXT, HOME  # noqa: E402
from weather_nlp.knowledge import gazetteer  # noqa: E402
from weather_nlp.nlu.predictor import RuleNLU  # noqa: E402
from weather_nlp.preprocessing import detect_language, tamil_stem, tokenize  # noqa: E402

CHENNAI = {"lat": 13.08, "lon": 80.27}


@pytest.fixture(autouse=True)
def _isolated_geocode_cache(tmp_path, monkeypatch):
    monkeypatch.setattr("weather_nlp.tools.weather.CACHE_DIR", tmp_path)


# ---------------------------------------------------------------- canonicalisation and language ID (no model)


@pytest.mark.parametrize(
    "word,offset",
    [("aaj", 0), ("aj", 0), ("kal", 1), ("kaal", 1), ("parso", 2), ("parson", 2), ("innaiku", 0), ("inniku", 0),
     ("naalai", 1), ("nalai", 1), ("naalaiku", 1), ("naalaikku", 1),
     ("आज", 0), ("कल", 1), ("परसों", 2), ("இன்று", 0), ("நாளைக்கு", 1), ("நாளை மறுநாள்", 2), ("today", 0), ("tomorrow", 1)],
)
def test_romanised_and_native_dates(word, offset):
    toks = tokenize(word)
    assert Canonicalizer().date(toks, toks) == {"offset": offset}


@pytest.mark.parametrize(
    "word,value",
    [("baarish", "rain"), ("barish", "rain"), ("garmi", "hot"), ("thand", "cold"), ("tapmaan", "temperature"),
     ("mazhai", "rain"), ("mazhaiya", "rain"), ("veyil", "sunny"), ("kulir", "cold"), ("temp", "temperature"),
     ("बारिश", "rain"), ("मींह", "rain"), ("மழை", "rain"), ("வெயில்", "sunny"), ("rain", "rain")],
)
def test_romanised_and_native_weather_words(word, value):
    assert Canonicalizer().lex.descriptor.first(tokenize(word)) == value


def test_romanised_kal_keeps_the_tense_rule():
    canon = Canonicalizer()
    nlu = {"slots": [{"type": "date", "value": "kal", "start": 0, "end": 1}]}
    assert canon.canonicalize(nlu, tokenize("kal barish hogi"))["date"] == {"offset": 1}
    assert canon.canonicalize(nlu, tokenize("kal barish hui thi"))["date"] == {"offset": -1}


@pytest.mark.parametrize("text", ["can you tell me a joke", "the parsonage is near the station", "what about the weather", "I like Chennai"])
def test_english_words_are_not_read_as_romanised_dates_or_weather(text):
    frame = Canonicalizer().canonicalize({"slots": []}, tokenize(text))
    assert frame["date"] is None and frame["descriptor"] is None


@pytest.mark.parametrize("text,span,offset", [("weather day after tomorrow", (3, 4), 2), ("நாளை மறுநாள் மழை வருமா", (0, 1), 2), ("parso barish", (0, 1), 2)])
def test_longest_date_phrase_beats_a_truncated_nlu_span(text, span, offset):
    toks = tokenize(text)
    nlu = {"slots": [{"type": "date", "value": " ".join(toks[span[0]:span[1]]), "start": span[0], "end": span[1]}]}
    assert Canonicalizer().canonicalize(nlu, toks)["date"] == {"offset": offset}


def test_the_day_after_counts_from_the_previous_date():
    nlu, canon, cm = RuleNLU(), Canonicalizer(), ContextManager()

    def turn(text):
        toks = tokenize(text)
        p = nlu.predict(toks)
        return cm.update(text, toks, detect_language(text)[0], p, canon.canonicalize(p, toks))

    assert turn("weather in Chennai tomorrow")[0]["slots"]["date"] == {"offset": 1}
    for expected in (2, 3):
        state, mode = turn("the day after?")
        assert mode == "followup" and state["intent"] == "weather_query"
        assert state["slots"]["date"] == {"offset": expected} and state["slots"]["place"]["canonical"] == "Chennai"
    assert turn("और उसके अगले दिन?")[0]["slots"]["date"] == {"offset": 4}
    cm.reset()
    turn("weather in Delhi on monday")
    assert turn("and the next day?")[0]["slots"]["date"] == {"weekday": 1}


@pytest.mark.parametrize(
    "surface,city",
    [("மதுரையில", "Madurai"), ("மதுரையில்", "Madurai"), ("மதுரையிலே", "Madurai"), ("கோவையில", "Coimbatore"),
     ("கோவையில்", "Coimbatore"), ("நெல்லையில", "Tirunelveli"), ("நெல்லையில்", "Tirunelveli"), ("சென்னையில", "Chennai"),
     ("சென்னையில்", "Chennai"), ("சென்னைல", "Chennai"), ("Madurai", "Madurai"), ("மதுரை", "Madurai")],
)
def test_colloquial_tamil_locatives_resolve(surface, city):
    assert gazetteer().lookup(surface) == city


@pytest.mark.parametrize("word", ["வெயில", "மயிலே", "கேரளாவில", "இருக்கில", "எப்படில"])
def test_colloquial_suffix_stripping_does_not_invent_cities(word):
    assert gazetteer().lookup(word) is None
    assert tamil_stem(word) == word  # the lookup-only analyses never apply in the single-best stemmer


@pytest.mark.parametrize(
    "text,lang",
    [("What about Delhi?", "en"), ("Weather in Mumbai today", "en"), ("What about Chennai?", "en"), ("Will it rain in Bangalore?", "en"),
     ("What about Madurai?", "en"), ("what's the weather in Delhi tomorrow", "en"),
     ("Delhi mein aaj mausam kaisa hai?", "hi"), ("aur kal?", "hi"), ("parso barish hogi?", "hi"), ("Chennai ka weather kaisa hai", "hi"),
     ("दिल्ली में आज मौसम कैसा है?", "hi"),
     ("Chennai la innaiku weather epdi?", "ta"), ("naalaiku?", "ta"), ("mazhai varuma?", "ta"), ("Madurai la?", "ta"),
     ("மதுரையில் இன்று வானிலை எப்படி?", "ta")],
)
def test_language_id_does_not_count_city_names(text, lang):
    assert detect_language(text)[0] == lang


HI_REFS = ["मेरे शहर में?", "मेरे शहर का मौसम", "मेरे यहाँ?", "मेरे यहां?", "अपने शहर में?", "वहाँ?", "वहां?", "उसी शहर में?"]
TA_REFS = ["நம்ம ஊர்ல?", "நம்ம ஊரில்?", "என் ஊரில்?", "எனது ஊரில்?", "இங்கே?", "இங்க?", "அங்கே?", "அங்க?", "அதே ஊரில்?"]
EN_REFS = ["What about my city?", "What about here?", "same city tomorrow?"]


@pytest.mark.parametrize("text", HI_REFS + TA_REFS + EN_REFS)
def test_contextual_place_references_are_read_without_a_tagged_place(text):
    frame = Canonicalizer().canonicalize({"slots": []}, tokenize(text))
    assert frame["place"]["canonical"] == CONTEXT


def test_reference_wins_over_a_partial_place_span_but_not_over_a_named_city():
    canon = Canonicalizer()
    toks = tokenize("நம்ம ஊர்ல?")  # MuRIL tags only "நம்ம"
    frame = canon.canonicalize({"slots": [{"type": "place_name", "value": "நம்ம", "start": 0, "end": 1}]}, toks)
    assert frame["place"] == {"canonical": CONTEXT, "surface": "நம்ம ஊர்ல"}
    assert canon.place("நம்ம")["canonical"] is None  # never a city
    toks = tokenize("मेरे शहर दिल्ली में मौसम")
    frame = canon.canonicalize({"slots": [{"type": "place_name", "value": "मेरे शहर दिल्ली", "start": 0, "end": 3}]}, toks)
    assert frame["place"]["canonical"] == "Delhi"
    # whole-token matching: இங்க ("here") must not match இங்கிலாந்து (England)
    assert Canonicalizer().canonicalize({"slots": []}, tokenize("இங்கிலாந்தில் வானிலை"))["place"] is None
    for word in ("home", "घर", "வீடு"):  # the user's own place stays a separate reference
        assert canon.place(word)["canonical"] == HOME


def _cm_turn(cm, text, nlu=RuleNLU(), canon=Canonicalizer()):
    toks = tokenize(text)
    p = nlu.predict(toks)
    return cm.update(text, toks, detect_language(text)[0], p, canon.canonicalize(p, toks))


def test_reference_resolves_to_the_conversation_city_in_the_state():
    cm = ContextManager()
    _cm_turn(cm, "दिल्ली में आज मौसम कैसा है")
    state, mode = _cm_turn(cm, "मेरे शहर में?")
    assert mode == "followup" and state["intent"] == "weather_query" and state["slots"]["place"]["canonical"] == "Delhi"
    state, _ = _cm_turn(cm, "நம்ம ஊர்ல நாளைக்கு?")
    assert state["slots"]["place"]["canonical"] == "Delhi" and state["slots"]["date"] == {"offset": 1}
    cm.reset()
    state, mode = _cm_turn(cm, "मेरे शहर में मौसम कैसा है?")
    assert mode == "new" and state["slots"]["place"] is None  # no city yet: browser location, else ask
    # a reference the NLU tagged as the place becomes the user's own place, like "home"
    toks = tokenize("நம்ம ஊர்ல வானிலை எப்படி?")
    tagged = {"intent": "weather_query", "intent_conf": 1.0, "slots": [{"type": "place_name", "value": "நம்ம", "start": 0, "end": 1}]}
    cm.reset()
    state, _ = cm.update("", toks, "ta", tagged, Canonicalizer().canonicalize(tagged, toks))
    assert state["slots"]["place"]["canonical"] == HOME


@pytest.mark.parametrize("text", ["वहाँ कौन है?", "is anyone there?", "hello there", "அங்கே யார் இருக்கிறார்கள்?"])
def test_a_reference_alone_does_not_make_an_unrelated_sentence_a_weather_followup(text):
    cm = ContextManager()
    _cm_turn(cm, "weather in Chennai today")
    state, mode = _cm_turn(cm, text)
    assert mode == "new" and state["intent"] != "weather_query"


def test_references_through_the_assistant_without_the_model():
    bot = WeatherAssistant(nlu=RuleNLU(), offline=True)
    first = bot.handle("दिल्ली में आज मौसम कैसा है")
    assert first["tool"]["payload"]["place"]["canonical"] == "Delhi"
    out = bot.handle("मेरे शहर में?")
    assert out["tool"]["payload"]["place"]["canonical"] == "Delhi" and out["reply_lang"] == "hi"
    assert bot.handle("வெளியே மழையா? அங்கே?")["tool"]["payload"]["place"]["canonical"] == "Delhi"
    assert bot.handle("वहाँ?")["tool"]["payload"]["place"]["canonical"] == "Delhi"
    bot.reset()
    out = bot.handle("मेरे शहर में मौसम कैसा है?")
    assert out["tool"]["error"] == "ask_place" and out["reply_lang"] == "hi" and "शहर" in out["response"]
    out = bot.handle("நம்ம ஊர்ல வானிலை எப்படி?")
    assert out["tool"]["error"] == "ask_place" and out["reply_lang"] == "ta"
    geo = bot.handle("நம்ம ஊர்ல வானிலை எப்படி?", here=CHENNAI)
    assert geo["tool"]["payload"]["place"]["canonical"] == "your location"


def test_trip_without_a_start_city_asks_instead_of_assuming_one():
    bot = WeatherAssistant(nlu=RuleNLU(), offline=True)
    bot.handle("சென்னையில் நாளை மழை பெய்யுமா?")
    out = bot.handle("அங்க போக எவ்வளவு நேரம் ஆகும்?")
    assert out["tool"]["error"] == "need_origin" and out["reply_lang"] == "ta"
    out = bot.handle("அங்க போக எவ்வளவு நேரம் ஆகும்?", here={"lat": 12.97, "lon": 77.59})
    assert out["tool"]["payload"]["origin"]["canonical"] == "your location"
    assert out["tool"]["payload"]["place"]["canonical"] == "Chennai"


def test_missing_model_folder_warns_instead_of_silently_using_rules(tmp_path):
    with pytest.warns(UserWarning, match="not found: falling back to the rule NLU"):
        bot = WeatherAssistant.from_dirs(tmp_path / "missing_model", offline=True)
    assert isinstance(bot.nlu, RuleNLU)


# Per-tab conversations (sessions) are tested in tests/test_sessions.py.


# ---------------------------------------------------------------- conversations through the deployed MuRIL model


@pytest.fixture(scope="module")
def deployed():
    from weather_nlp.dialect.identifier import DialectIdentifier
    from weather_nlp.nlu.predictor import TransformerNLU

    svm = MODELS_DIR / "dialect_id" / "svm.joblib"
    return TransformerNLU(_RETRAINED), DialectIdentifier.load(svm) if svm.exists() else None


def outcome(out):
    tool = out["tool"]
    slots = out["state"]["slots"]
    place = (tool.get("payload") or {}).get("place") or {}
    return {
        "status": tool.get("status"),
        "error": tool.get("error"),
        "place": place.get("canonical"),
        "date": slots.get("date"),
        "descriptor": slots.get("descriptor"),
        "reply_lang": out["reply_lang"],
    }


CASES = [
    # --- follow-ups that keep the weather context (place, date, parameter)
    pytest.param(["What is the weather in Chennai today?", "What about tomorrow?", "And the day after?"], None,
                 {"status": "ok", "place": "Chennai", "date": {"offset": 2}}, id="en-slotless-and-the-day-after"),
    pytest.param(["What is the weather in Chennai today?", "And the day after?", "How about the temperature?"], None,
                 {"status": "ok", "place": "Chennai", "descriptor": "temperature"}, id="en-misread-turn-does-not-poison-context"),
    pytest.param(["What is the weather in Chennai today?", "And the day after?", "What about Delhi?"], None,
                 {"status": "ok", "place": "Delhi"}, id="en-what-about-city-after-misread-turn"),
    pytest.param(["Weather in Delhi tomorrow", "What about Chennai?"], None,
                 {"status": "ok", "place": "Chennai", "date": {"offset": 1}}, id="en-what-about-chennai"),
    pytest.param(["Weather in Chennai", "set an alarm for 6 am", "Will it rain?"], None,
                 {"status": "ok", "place": "Chennai", "descriptor": "rain"}, id="en-unrelated-turn-keeps-weather-context"),
    pytest.param(["Weather in Chennai", "set an alarm for 6 am"], None, {"status": "unsupported"}, id="en-unrelated-turn-is-unsupported"),
    pytest.param(["Weather in Chennai", "thank you"], None, {"status": "unsupported"}, id="en-thanks-does-not-repeat-forecast"),
    pytest.param(["दिल्ली में आज मौसम कैसा है", "और कल का मौसम?", "वहाँ बारिश होगी?"], None,
                 {"status": "ok", "place": "Delhi", "date": {"offset": 1}, "descriptor": "rain"}, id="hi-native-followups"),
    pytest.param(["दिल्ली में आज मौसम कैसा है", "और परसों?", "तापमान कितना है?"], None,
                 {"status": "ok", "place": "Delhi", "date": {"offset": 2}, "descriptor": "temperature"}, id="hi-day-after-and-temperature"),
    pytest.param(["சென்னையில் இன்று வானிலை எப்படி?", "நாளைக்கு எப்படி?", "மதுரை பற்றி?", "அங்கே மழை பெய்யுமா?"], None,
                 {"status": "ok", "place": "Madurai", "date": {"offset": 1}, "descriptor": "rain"}, id="ta-native-followups"),
    pytest.param(["சென்னையில் இன்று வானிலை எப்படி?", "நாளை மறுநாள்?", "வெப்பநிலை எவ்வளவு?"], None,
                 {"status": "ok", "place": "Chennai", "date": {"offset": 2}, "descriptor": "temperature"}, id="ta-day-after-and-temperature"),
    pytest.param(["Chennai ka weather kaisa hai", "aur kal ka?", "what about Mumbai?"], None,
                 {"status": "ok", "place": "Mumbai", "date": {"offset": 1}}, id="codemix-what-about-city"),
    pytest.param(["कल बेंगलुरु में बारिश होगी क्या", "और परसों?"], None,
                 {"status": "ok", "place": "Bengaluru", "date": {"offset": 2}, "descriptor": "rain"}, id="explicit-bengaluru-stays"),
    # --- no silent Bengaluru: use the browser location, else ask which city
    pytest.param(["Weather in Narnia", "What about tomorrow?"], None, {"status": "error", "error": "ask_place"}, id="unknown-place-then-followup-asks"),
    pytest.param(["How is the weather?"], None, {"status": "error", "error": "ask_place"}, id="no-place-asks"),
    pytest.param(["Weather in Chennai", "What's the weather at home?"], None, {"status": "error", "error": "ask_place"}, id="home-without-location-asks"),
    pytest.param(["Weather in Chennai", "What's the weather at home?", "And tomorrow?"], None,
                 {"status": "ok", "place": "Chennai", "date": {"offset": 1}}, id="home-ask-keeps-last-city"),
    # phase 2.1 changed this one: "நம்ம ஊர்ல" now means the city the conversation is on (it used to ask)
    pytest.param(["சென்னை வானிலை எப்படி", "நம்ம ஊர்ல வானிலை எப்படி?"], None,
                 {"status": "ok", "place": "Chennai", "reply_lang": "ta"}, id="ta-our-town-after-city-keeps-it"),
    pytest.param(["நார்னியாவில் இன்னைக்கு வானிலை எப்படி இருக்கு", "நாளைக்கு?"], None,
                 {"status": "error", "error": "ask_place"}, id="ta-unknown-place-then-followup-asks"),
    pytest.param(["Weather in Pune", "What about Narnia?", "And tomorrow?"], None,
                 {"status": "ok", "place": "Pune", "date": {"offset": 1}}, id="unresolved-city-keeps-previous-city"),
    pytest.param(["What's the weather here?"], CHENNAI, {"status": "ok", "place": "your location"}, id="geo-here"),
    pytest.param(["How is the weather?", "And tomorrow?"], CHENNAI,
                 {"status": "ok", "place": "your location", "date": {"offset": 1}}, id="geo-no-place-then-followup"),
    pytest.param(["Weather in Delhi", "What's the weather at home?"], CHENNAI, {"status": "ok", "place": "your location"}, id="geo-home"),
    # --- romanised Hindi / Tanglish, longest date phrase, colloquial Tamil places, English with city names
    pytest.param(["Weather in Mumbai today", "day after tomorrow?"], None, {"date": {"offset": 2}}, id="day-after-tomorrow-span"),
    pytest.param(["Delhi mein aaj mausam kaisa hai", "aur kal?"], None,
                 {"status": "ok", "place": "Delhi", "date": {"offset": 1}}, id="romanised-aur-kal"),
    pytest.param(["Chennai temperature kal"], None, {"place": "Chennai", "date": {"offset": 1}, "descriptor": "temperature"}, id="romanised-kal-in-query"),
    pytest.param(["Chennai la weather eppadi irukku", "naalaiku eppadi?"], None,
                 {"place": "Chennai", "date": {"offset": 1}}, id="tanglish-naalaiku"),
    pytest.param(["Delhi mein aaj mausam kaisa hai", "wahan barish hogi?"], None, {"descriptor": "rain"}, id="romanised-barish"),
    pytest.param(["மதுரையில இன்னைக்கு வானிலை எப்படி இருக்கு"], None, {"status": "ok", "place": "Madurai"}, id="madurai-colloquial-locative"),
    pytest.param(["கோவையில இன்னைக்கு வெதர் எப்படிங்க"], None, {"status": "ok", "place": "Coimbatore"}, id="kongu-colloquial-locative"),
    pytest.param(["நெல்லையில இன்னைக்கு வானிலை எப்படி இருக்குலே"], None, {"status": "ok", "place": "Tirunelveli"}, id="nellai-colloquial-locative"),
    pytest.param(["Weather in Chennai tomorrow", "What about Delhi?"], None, {"place": "Delhi", "reply_lang": "en"}, id="english-followup-stays-english"),
    # --- phase 2.1: "my city" / "वहाँ" / "நம்ம ஊர்ல" mean the city the conversation is on
    *[pytest.param(["दिल्ली में आज मौसम कैसा है?", t], None, {"status": "ok", "place": "Delhi", "reply_lang": "hi"}, id=f"hi-ref {t}") for t in HI_REFS],
    *[pytest.param(["மதுரையில் இன்று வானிலை எப்படி?", t], None, {"status": "ok", "place": "Madurai", "reply_lang": "ta"}, id=f"ta-ref {t}") for t in TA_REFS],
    *[pytest.param(["Weather in Chennai today.", t], None, {"status": "ok", "place": "Chennai", "reply_lang": "en"}, id=f"en-ref {t}") for t in EN_REFS],
    pytest.param(["मेरे शहर में मौसम कैसा है?"], None, {"status": "error", "error": "ask_place", "reply_lang": "hi"}, id="hi-ref-no-city-asks"),
    pytest.param(["நம்ம ஊர்ல வானிலை எப்படி?"], None, {"status": "error", "error": "ask_place", "reply_lang": "ta"}, id="ta-ref-no-city-asks"),
    pytest.param(["நம்ம ஊர்ல வானிலை எப்படி?"], CHENNAI, {"status": "ok", "place": "your location"}, id="ta-ref-no-city-uses-browser-location"),
    pytest.param(["What's the weather in my city?"], None, {"status": "error", "error": "ask_place", "reply_lang": "en"}, id="en-ref-no-city-asks"),
    pytest.param(["Weather in Pune", "What's the weather at home?", "मेरे शहर में?"], None,
                 {"status": "ok", "place": "Pune", "reply_lang": "hi"}, id="unanswered-home-does-not-replace-city"),
    pytest.param(["Weather in Pune", "Weather in Narnia", "वहाँ?"], None,
                 {"status": "ok", "place": "Pune", "reply_lang": "hi"}, id="failed-city-does-not-replace-city"),
    *[pytest.param(["Weather in Chennai today.", t], None, {"status": "unsupported"}, id=f"not-weather {t}")
      for t in ["वहाँ कितने लोग रहते हैं?", "वहाँ कौन है?", "is anyone there?", "hello there", "are you there?",
                "அங்கே யார் இருக்கிறார்கள்?", "my city has a lot of traffic", "मेरे शहर की जनसंख्या कितनी है?"]],
]


@requires_muril
@pytest.mark.parametrize("turns,here,want", CASES)
def test_followup(deployed, turns, here, want):
    bot = WeatherAssistant(nlu=deployed[0], dialect_id=deployed[1], offline=True)
    used = []
    for text in turns:
        out = bot.handle(text, here=here)
        used.append(outcome(out)["place"])
    got = outcome(out)
    assert {k: got[k] for k in want} == want, f"turn places {used}, last turn {got}"
    if want.get("place") != "Bengaluru":
        assert "Bengaluru" not in used, f"answered for Bengaluru without being asked: {used}"


def T(text, place, offset=None, descriptor=None, lang=None):
    """One turn and what it must answer: place, date offset, weather type and reply language."""
    want = {"status": "ok", "place": place}
    if offset is not None:
        want["date"] = {"offset": offset}
    if descriptor is not None:
        want["descriptor"] = descriptor
    if lang is not None:
        want["reply_lang"] = lang
    return text, want


CONVERSATIONS = [
    # spec section 5, every turn checked
    pytest.param([T("Weather in Chennai today.", "Chennai", 0, lang="en"), T("What about tomorrow?", "Chennai", 1, lang="en"),
                  T("How about the temperature?", "Chennai", 1, "temperature", "en"), T("And the day after?", "Chennai", 2, "temperature", "en"),
                  T("And the day after?", "Chennai", 3, "temperature", "en")], id="english"),
    pytest.param([T("दिल्ली में आज मौसम कैसा है?", "Delhi", 0, lang="hi"), T("और कल?", "Delhi", 1, lang="hi"),
                  T("परसों बारिश होगी?", "Delhi", 2, "rain", "hi"), T("और उसके अगले दिन?", "Delhi", 3, "rain", "hi")], id="hindi"),
    pytest.param([T("Delhi mein aaj mausam kaisa hai?", "Delhi", 0, lang="hi"), T("aur kal?", "Delhi", 1, lang="hi"),
                  T("parso barish hogi?", "Delhi", 2, "rain", "hi")], id="romanised-hindi"),
    pytest.param([T("மதுரையில் இன்று வானிலை எப்படி?", "Madurai", 0, lang="ta"), T("நாளைக்கு மழை பெய்யுமா?", "Madurai", 1, "rain", "ta"),
                  T("அங்கே வெயில் இருக்குமா?", "Madurai", 1, "sunny", "ta"), T("மறுநாள்?", "Madurai", 2, "sunny", "ta")], id="tamil"),
    pytest.param([T("Chennai la innaiku weather epdi?", "Chennai", 0, lang="ta"), T("naalaiku?", "Chennai", 1, lang="ta"),
                  T("mazhai varuma?", "Chennai", 1, "rain", "ta"), T("kulir irukuma?", "Chennai", 1, "cold", "ta")], id="tanglish"),
    pytest.param([T("Weather in Mumbai today", "Mumbai", 0, lang="en"), T("day after tomorrow?", "Mumbai", 2, lang="en"),
                  T("the day after?", "Mumbai", 3, lang="en")], id="longest-date-then-relative"),
    # language switching
    pytest.param([T("Weather in Chennai tomorrow", "Chennai", 1, lang="en"), T("और परसों?", "Chennai", 2, lang="hi"),
                  T("மழை பெய்யுமா?", "Chennai", 2, "rain", "ta"), T("What about Delhi?", "Delhi", 2, "rain", "en")], id="switch-en-hi-ta-en"),
    pytest.param([T("Mumbai mein aaj mausam kaisa hai", "Mumbai", 0, lang="hi"), T("naalaiku?", "Mumbai", 1, lang="ta"),
                  T("How about the temperature?", "Mumbai", 1, "temperature", "en")], id="switch-romanised-hi-tanglish-en"),
    pytest.param([T("Weather in Mumbai today", "Mumbai", 0, lang="en"), T("What about Chennai?", "Chennai", 0, lang="en"),
                  T("Will it rain in Bangalore?", "Bengaluru", 0, "rain", "en")], id="english-with-city-names"),
    # dialects
    pytest.param([T("पटना में आज मौसम कइसन बा", "Patna", 0, lang="hi"), T("आ काल्ह?", "Patna", 1, lang="hi"),
                  T("उहाँ पानी पड़ी?", "Patna", 1, "rain", "hi")], id="bhojpuri"),
    pytest.param([T("रोहतक में आज मौसम किसा सै", "Rohtak", 0, lang="hi"), T("अर काल?", "Rohtak", 1, lang="hi"),
                  T("उरै मींह आवैगा?", "Rohtak", 1, "rain", "hi")], id="haryanvi"),
    pytest.param([T("मुंबई में आज मौसम कैसा है रे", "Mumbai", 0, lang="hi"), T("और कल का क्या?", "Mumbai", 1, lang="hi"),
                  T("बारिश पड़ेगी क्या?", "Mumbai", 1, "rain", "hi")], id="bambaiya"),
    pytest.param([T("Mumbai mein aaj mausam kaisa hai re", "Mumbai", 0, lang="hi"), T("aur kal kya scene?", "Mumbai", 1, lang="hi"),
                  T("baarish padegi kya?", "Mumbai", 1, "rain", "hi")], id="bambaiya-romanised"),
    pytest.param([T("சென்னைல இன்னிக்கு வெதர் எப்டி?", "Chennai", 0, lang="ta"), T("நாளைக்கு எப்டி?", "Chennai", 1, lang="ta"),
                  T("மழை வருமா?", "Chennai", 1, "rain", "ta")], id="chennai-tamil"),
    pytest.param([T("கோவையில இன்னைக்கு வெதர் எப்படிங்க", "Coimbatore", 0, lang="ta"), T("நாளைக்குங்க?", "Coimbatore", 1, lang="ta"),
                  T("மழை வருமுங்களா?", "Coimbatore", 1, "rain", "ta")], id="kongu-tamil"),
    pytest.param([T("மதுரையில இன்னைக்கு வானிலை எப்படி இருக்கு", "Madurai", 0, lang="ta"), T("நாளைக்கு?", "Madurai", 1, lang="ta"),
                  T("அங்க மழை வருமா?", "Madurai", 1, "rain", "ta")], id="madurai-tamil"),
    pytest.param([T("நெல்லையில இன்னைக்கு வானிலை எப்படி இருக்குலே", "Tirunelveli", 0, lang="ta"), T("நாளைக்கு எப்படிலே?", "Tirunelveli", 1, lang="ta"),
                  T("மழை வருமாலே?", "Tirunelveli", 1, "rain", "ta")], id="nellai-tamil"),
    # phase 2.1: contextual place references
    pytest.param([T("दिल्ली में आज मौसम कैसा है?", "Delhi", 0, lang="hi"), T("मेरे शहर में?", "Delhi", 0, lang="hi")], id="hindi-my-city"),
    pytest.param([T("மதுரையில் இன்று வானிலை எப்படி?", "Madurai", 0, lang="ta"), T("நம்ம ஊர்ல?", "Madurai", 0, lang="ta")], id="tamil-our-town"),
    pytest.param([T("Weather in Chennai today.", "Chennai", 0, lang="en"), T("What about my city?", "Chennai", 0, lang="en")], id="english-my-city"),
    pytest.param([T("Weather in Chennai today.", "Chennai", 0, lang="en"), T("मेरे शहर में कल?", "Chennai", 1, lang="hi"),
                  T("நாளைக்கு?", "Chennai", 1, lang="ta"), T("And the day after?", "Chennai", 2, lang="en"),
                  T("அங்கே மழை பெய்யுமா?", "Chennai", 2, "rain", "ta"), T("उसी शहर में परसों?", "Chennai", 2, "rain", "hi")],
                 id="references-across-languages"),
]


@requires_muril
def test_conversations_share_the_model_safely_at_the_same_time(deployed):
    import threading

    base = WeatherAssistant(nlu=deployed[0], dialect_id=deployed[1], offline=True)
    cities = ["Chennai", "Delhi", "Mumbai", "Kolkata", "Pune", "Jaipur", "Patna", "Madurai"]
    out, errors = {}, []

    def talk(city):
        try:
            bot = base.new_conversation()  # same loaded MuRIL, own dialogue state
            out[city] = (outcome(bot.handle(f"weather in {city} tomorrow")), outcome(bot.handle("and the day after?")))
        except Exception as e:  # e.g. the fast tokenizer's "Already borrowed" without the model lock
            errors.append(repr(e))

    threads = [threading.Thread(target=talk, args=(c,)) for c in cities]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    for city, (first, second) in out.items():
        assert first["place"] == city and second["place"] == city and second["date"] == {"offset": 2}, (city, first, second)


@requires_muril
@pytest.mark.parametrize("turns", CONVERSATIONS)
def test_conversation(deployed, turns):
    bot = WeatherAssistant(nlu=deployed[0], dialect_id=deployed[1], offline=True)
    for i, (text, want) in enumerate(turns):
        got = outcome(bot.handle(text))
        assert {k: got[k] for k in want} == want, f"turn {i + 1} {text!r}: {got}"
