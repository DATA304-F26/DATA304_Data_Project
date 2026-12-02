"""Matches raw amenity text to the common amenity list in constants.AMENITY_ALIASES.

Airbnb and Vrbo word the same amenity in many ways ("Wifi", "Available in the apartment:
Free WiFi", "Internet access"), so each raw amenity goes through these steps, stopping at
the first one that finds a match:

    0. Skip / negation  room counts, unit sizes, nearby places and views are not amenities;
                        spaCy's dependency parse finds negated amenities ("No onsite parking
                        available", "Smoking not allowed"), which must not count.
    1. Alias            the text, with or without words like "free"/"private", is exactly
                        one of the aliases.
    2. Fuzzy            rapidfuzz finds an alias that is a close spelling match
                        (score >= AMENITY_FUZZY_CUTOFF), e.g. "firepit" -> "fire pit".
    3. spaCy            the text is parsed into noun phrases; their lemmas, head nouns and
                        modifying nouns are looked up in AMENITY_KEYWORDS. This handles
                        brand names and extra words ("Whirlpool refrigerator", "window AC
                        unit") and lists ("kitchen, washer and dryer, laundry").

Results are cached per distinct raw string, so the ~1,700 distinct strings are parsed once
however many listings repeat them.
"""

from __future__ import annotations

import re
from functools import lru_cache

from rapidfuzz import fuzz, process

from .constants import (
    AMENITY_ALIASES, AMENITY_FUZZY_CUTOFF, AMENITY_KEYWORDS, AMENITY_SKIP_PATTERN,
)

SPACY_MODEL = "en_core_web_sm"

# alias text -> standard name
_ALIAS_TO_STD = {alias: std for std, aliases in AMENITY_ALIASES.items() for alias in aliases}
_ALIAS_CHOICES = list(_ALIAS_TO_STD)
_MULTIWORD_KEYWORDS = sorted((k for k in AMENITY_KEYWORDS if " " in k), key=len, reverse=True)
_SKIP_RE = re.compile(AMENITY_SKIP_PATTERN)

# Words that describe an amenity rather than name it.
_QUALIFIERS_RE = re.compile(
    r"\b(free|paid|shared|private|communal|limited|onsite|on-site|stainless steel|"
    r"on premises|off premises|in building|in unit|always at the listing|"
    r"available upon request|\d+ inch)\b"
)


@lru_cache(maxsize=1)
def _nlp():
    import spacy
    try:
        return spacy.load(SPACY_MODEL, disable=["ner"])
    except OSError as e:
        raise OSError(f"spaCy model '{SPACY_MODEL}' is not installed. "
                      f"Run: python -m spacy download {SPACY_MODEL}") from e


def _tidy(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip(" ,.;")


def core_text(text: str) -> str:
    """Lowercases and cuts off the details around an amenity, keeping words like "private".

    "Available in the apartment: Free WiFi"     -> "free wifi"
    "Private backyard – Not fully fenced"       -> "private backyard"
    "Coffee maker: Keurig coffee machine"       -> "coffee maker"
    "55 inch HDTV with Roku"                    -> "55 inch hdtv"
    "Children's books and toys for ages 0-2..." -> "children's books and toys"
    """
    s = text.lower().replace("’", "'").replace("‘", "'")
    s = re.sub(r"^(available in [^:]+|note from host):\s*", "", s)
    s = re.sub(r"\([^)]*\)", " ", s)                      # parenthetical notes
    s = re.split(r"\s[–—-]\s|:|\swith\s|\sfor ages\s", s)[0]  # details after these
    return _tidy(s)


def simplify(text: str) -> str:
    """core_text() without the words that describe an amenity rather than name it.

    "Available in the apartment: Free WiFi" -> "wifi"
    "Free dryer – In unit"                  -> "dryer"
    """
    return _tidy(_QUALIFIERS_RE.sub(" ", core_text(text)))


def is_negated(doc) -> bool:
    """True when the amenity is stated as absent: "no elevator", "pets not allowed"."""
    return any(t.dep_ == "neg" or (t.lower_ in ("no", "without") and t.dep_ in ("det", "prep"))
               for t in doc)


def _keyword(token) -> str | None:
    """Standard name for one token, by its lemma or, failing that, its exact text."""
    return AMENITY_KEYWORDS.get(token.lemma_) or AMENITY_KEYWORDS.get(token.lower_)


def _phrase_lookup(words) -> str | None:
    """Standard name for a phrase: a multi-word keyword first, then the head noun, then the
    words before it from right to left (so "Whirlpool refrigerator" is a refrigerator)."""
    words = [t for t in words if not t.is_punct and t.pos_ != "DET"]
    if not words:
        return None
    for text in (" ".join(t.lemma_ for t in words), " ".join(t.lower_ for t in words)):
        hit = next((AMENITY_KEYWORDS[k] for k in _MULTIWORD_KEYWORDS
                    if re.search(rf"\b{re.escape(k)}\b", text)), None)
        if hit:
            return hit
    return next((h for h in map(_keyword, reversed(words)) if h), None)


def _spacy_lookup(doc) -> list[str]:
    found: list[str] = []
    for chunk in doc.noun_chunks:
        hit = _phrase_lookup(list(chunk))
        if hit and hit not in found:
            found.append(hit)
    if not found:
        # The small spaCy model sometimes mis-tags short fragments ("GE oven" parsed with
        # "oven" as a proper-noun root and no noun chunk), so the matcher falls back to the whole text.
        hit = _phrase_lookup(list(doc))
        if hit:
            found.append(hit)
    return found


@lru_cache(maxsize=None)
def match_amenity(raw: str) -> tuple[tuple[str, ...], str]:
    """Standard amenity name(s) for one raw amenity, and the step that matched it.

    The step is one of: alias, fuzzy, spacy, list (comma-separated parts matched one by
    one), negated, skipped, unmatched.
    """
    core = core_text(raw)
    s = simplify(raw)
    if "," in core and core not in _ALIAS_TO_STD:
        # A list in one string ("Kitchen, playground, game room, skiing nearby"): each
        # part is matched on its own, so one "nearby" or "no" part does not discard the rest.
        found: list[str] = []
        for part in core.split(","):
            found += [std for std in match_amenity(part.strip())[0] if std not in found]
        return tuple(found), ("list" if found else "unmatched")
    if not s or _SKIP_RE.search(s) or _SKIP_RE.search(raw.lower()):
        return (), "skipped"
    # Negation is checked on the core text only, so "Private backyard – Not fully fenced"
    # is still a backyard while "No onsite parking available" is not parking.
    if is_negated(_nlp()(core)):
        return (), "negated"
    for text in (core, s):  # "private entrance" is an alias; "private pool" simplifies to "pool"
        if text in _ALIAS_TO_STD:
            return (_ALIAS_TO_STD[text],), "alias"
    best = process.extractOne(s, _ALIAS_CHOICES, scorer=fuzz.ratio, score_cutoff=AMENITY_FUZZY_CUTOFF)
    if best:
        return (_ALIAS_TO_STD[best[0]],), "fuzzy"
    found = _spacy_lookup(_nlp()(s))
    if found:
        return tuple(found), "spacy"
    return (), "unmatched"


def standardize(items: list[str]) -> list[str]:
    """Standard amenity names for a listing's raw amenities, without repeats, in order."""
    out: list[str] = []
    for item in items:
        for std in match_amenity(item)[0]:
            if std not in out:
                out.append(std)
    return out
