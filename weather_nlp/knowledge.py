"""Language-independent knowledge: place gazetteer and canonical value lexicons."""

import json
import re
from functools import lru_cache

from .config import RESOURCES
from .preprocessing import fold, tamil_stem_candidates, token_script, tokenize

# Sound-alike key for speech input only: Whisper spells place names by ear (भंगलुरू, பெங்கலோரு, Bangaluru),
# so compare them with aspirated/plain, long/short vowels and merged Tamil l/n/r sounds treated as equal.
# Latin spellings (English names and romanised Hindi/Tamil) drop the h of bh/dh/th/kh..., ee=i, oo=u, w=v
# and doubled letters.
_SOUND = str.maketrans(
    {
        **dict(zip("खघछझठढथधफभशषण", "कगचजटडतदपबससन")),
        **dict(zip("ीूैौॉईऊऐऔ", "िुेोोइउएओ")),
        "ं": "म",  # anusvara before a labial is म (मुंबई ~ मुमबई)
        "्": None,
        **dict(zip("ளழணநறீூேோஈஊஏஓ", "லலனனரிுெொஇஉஎஒ")),
        "்": None,
    }
)


# Vowels (Latin, Devanagari and Tamil letters and signs). Spelling and ASR variation sits mostly in vowels, so
# between two equally close places the one with fewer consonant edits wins (Bangaluru is Bengaluru, not
# Mangaluru).
_VOWELS = re.compile(r"[aeiouऄ-औा-ौஅ-ஔா-ௌ]")


def _sound(s):
    if token_script(s) == "en":
        s = re.sub(r"[^a-z]", "", s.lower()).replace("ee", "i").replace("oo", "u").replace("w", "v")
        return re.sub(r"(.)\1+", r"\1", re.sub(r"([bcdgjkpt])h", r"\1", s))
    return fold(s).translate(_SOUND)


def _edits(a, b):
    """Levenshtein distance."""
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]


class FormMatcher:
    """Finds non-overlapping, longest-first occurrences of multi-lingual surface forms.

    Tamil forms match as token prefixes so that inflected forms (நாளைக்கு, வெயிலாக) hit the base
    entry; other forms must match exactly after folding.
    """

    def __init__(self, entries, tamil_prefix: bool = True):
        # entries: list of (form_tokens, value, lang); tamil_prefix=False matches every form as whole tokens
        entries = sorted(entries, key=lambda e: (-len(e[0]), -len("".join(e[0]))))
        self.entries = [
            (tuple(fold(t) for t in form), tuple(tamil_prefix and token_script(t) == "ta" for t in form), value, lang)
            for form, value, lang in entries
        ]

    def find(self, tokens):
        tokens = [fold(t) for t in tokens]
        used = [False] * len(tokens)
        hits = []
        for form, prefix, value, lang in self.entries:
            L = len(form)
            for i in range(len(tokens) - L + 1):
                if any(used[i : i + L]):
                    continue
                if all(tokens[i + j].startswith(form[j]) if prefix[j] else tokens[i + j] == form[j] for j in range(L)):
                    hits.append((i, i + L, value, lang))
                    for j in range(i, i + L):
                        used[j] = True
        return sorted(hits, key=lambda h: h[0])

    def first(self, tokens):
        hits = self.find(tokens)
        return hits[0][2] if hits else None


class Gazetteer:
    def __init__(self, path=RESOURCES / "gazetteer.json"):
        with open(path, encoding="utf-8") as f:
            self.places = json.load(f)
        self.index = {}
        for canon, info in self.places.items():
            for lang in ("en", "hi", "ta"):
                for form in info.get(lang, []):
                    self.index[" ".join(fold(t) for t in tokenize(form))] = canon
        self.max_len = max(len(k.split()) for k in self.index)

    def _lookup_seq(self, toks):
        key = " ".join(fold(t) for t in toks)
        if key in self.index:
            return self.index[key]
        if toks and token_script(toks[-1]) == "ta":
            for cand in tamil_stem_candidates(toks[-1])[1:]:
                key = " ".join([fold(t) for t in toks[:-1]] + [fold(cand)])
                if key in self.index:
                    return self.index[key]
        return None

    def lookup(self, text_or_tokens):
        """Canonical place for a slot value, trying sub-spans so 'சென்னை நகரில்' or 'मुंबई महाराष्ट्र' resolve."""
        toks = tokenize(text_or_tokens) if isinstance(text_or_tokens, str) else list(text_or_tokens)
        for L in range(min(self.max_len, len(toks)), 0, -1):
            for i in range(len(toks) - L + 1):
                canon = self._lookup_seq(toks[i : i + L])
                if canon:
                    return canon
        return None

    def find_spans(self, tokens):
        """All (start, end, canonical) place mentions in an utterance."""
        spans, i = [], 0
        while i < len(tokens):
            for L in range(min(self.max_len, len(tokens) - i), 0, -1):
                canon = self._lookup_seq(tokens[i : i + L])
                if canon:
                    spans.append((i, i + L, canon))
                    i += L
                    break
            else:
                i += 1
        return spans

    def sounds_like(self, value):
        """Speech input only: the known places a slot value sounds like, for Whisper's by-ear spellings.

        Returns a sorted list: empty (no match), one place (a correction) or several equally close places
        (the caller asks which one). Callers use it only for a span the NLU already tagged as a place and
        that ``lookup`` missed. Each word is compared with gazetteer forms of its own script (Devanagari,
        Tamil or Latin). Keys of 5-8 sounds may differ by one edit, 9+ by two, shorter ones must match
        exactly (இந்து must not become Indore). Tamil case endings are stripped first. Equally close places
        are ranked by consonant edits, then by the Tamil glide; a tie that is still left is returned whole.
        """
        if not hasattr(self, "_sound_forms"):
            self._sound_forms = [
                (key, _VOWELS.sub("", key), canon, token_script(form))
                for canon, info in self.places.items()
                for lang in ("en", "hi", "ta")
                for form in info.get(lang, [])
                if len(form.split()) == 1
                for key in [_sound(form)]
            ]
        best, hits = None, set()
        for word in tokenize(value):
            script = token_script(word)
            if script not in ("en", "hi", "ta"):
                continue
            for stem in tamil_stem_candidates(word) if script == "ta" else [word]:
                key = _sound(stem)
                if len(key) < 3:
                    continue
                limit = (len(key) - 1) // 4
                # Tamil glide before a case ending: -யில் follows i/e/ai stems, -வில் u/o/ā stems, which
                # settles near-ties (மதுரியில் is மதுரை Madurai, not மதுரா Mathura).
                glide = word[len(stem)] if word != stem and word.startswith(stem) else ""
                consonants = _VOWELS.sub("", key)
                for form_key, form_consonants, canon, form_script in self._sound_forms:
                    if form_script != script or abs(len(form_key) - len(key)) > limit:
                        continue
                    d = _edits(key, form_key)
                    if d > limit:
                        continue
                    clash = (glide == "ய" and form_key[-1] not in "ிெை") or (glide == "வ" and form_key[-1] not in "ுொா")
                    rank = (d, _edits(consonants, form_consonants), clash)
                    if best is None or rank < best:
                        best, hits = rank, {canon}
                    elif rank == best:
                        hits.add(canon)
        return sorted(hits)

    def coords(self, canon):
        info = self.places.get(canon)
        return (info["lat"], info["lon"]) if info else None

    def display(self, canon, lang):
        info = self.places.get(canon)
        if not info:
            return canon
        if lang == "en":
            return canon
        return info.get(lang, [canon])[0]

    def surface_forms(self, canon, lang):
        return self.places[canon].get(lang, [])


class CanonicalLexicon:
    def __init__(self, path=RESOURCES / "canonical.json"):
        with open(path, encoding="utf-8") as f:
            self.raw = json.load(f)
        self.date = self._matcher("date")
        self.timeofday = self._matcher("timeofday")
        self.descriptor = self._matcher("descriptor")
        self.home = FormMatcher(
            [(tokenize(f), "home", lang) for lang, forms in self.raw["home"].items() for f in forms]
        )
        self.context = FormMatcher(
            [(tokenize(f), "context", lang) for lang, forms in self.raw["context"].items() for f in forms], tamil_prefix=False
        )
        self.followup = FormMatcher(
            [(tokenize(f), "followup", lang) for lang, forms in self.raw["followup_markers"].items() for f in forms]
        )
        self.past_markers = {fold(m) for forms in self.raw["past_markers"].values() for m in forms}

    def _matcher(self, key):
        entries = []
        for e in self.raw[key]:
            for lang in ("en", "hi", "ta"):
                for form in e.get(lang, []):
                    toks = tokenize(form)
                    if toks:
                        entries.append((toks, e["value"], lang))
        return FormMatcher(entries)


@lru_cache(maxsize=1)
def gazetteer() -> Gazetteer:
    return Gazetteer()


@lru_cache(maxsize=1)
def canonical_lexicon() -> CanonicalLexicon:
    return CanonicalLexicon()
