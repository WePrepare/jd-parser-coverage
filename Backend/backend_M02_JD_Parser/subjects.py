"""A posting that names a whole subject ("Operating systems", "DBMS") asks for every topic in it.

M04's ontology is deliberately fine-grained: "DSA is too coarse to act on", so it holds Deadlocks and Database Indexing
and no concept called "Operating systems". A requirement that names the subject therefore resolved to nothing and the
screen said "no concept yet", though operating systems, networks, databases and data structures are the platform's own
interview tracks (20 Dec live run, row 37).

Such a requirement is grounded in the topics of the M05 interview track it names. The tracks are read live from
`GET /v1/bank/tracks`, never copied: a track's topics are its `concept_ids` (the concepts the bank holds questions for),
and what a posting may call it is derived from the track itself:

* its title, the title without its brackets, what is in the brackets, and each part of an "X and Y" title
  ("Databases (DBMS and SQL)" gives "databases", "dbms" and "sql");
* its id without "_verbal" ("os", "dbms", "dsa", "system design");
* the initials of its title ("Operating systems" gives "OS", "Data structures and algorithms" gives "DSA");
* the `aliases` M05 lists for what no word of the title says ("Database management systems", "networking").

Names are compared whole, case and punctuation aside, with a word's plural "s" dropped and a trailing "concepts" or
"fundamentals" ignored in a posting's label. A name two tracks share names neither. At run time only ids M04 actually
serves are used, and with M04 or M05 unreachable nothing is expanded: an id nobody confirmed is how a dead id reached
sixty students once (see `FALLBACK_RESOLUTIONS`).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from backend_M02_JD_Parser.labels import normalise_alias

#: Words between the parts of a title, left out of its initials.
_JOINERS = frozenset({"and", "of", "the", "for", "in"})

#: What a posting adds to a subject's name without changing the subject: "OS concepts", "DBMS fundamentals".
_QUALIFIERS = frozenset({"concepts", "concept", "fundamentals", "basics", "knowledge"})


def _singular(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _key(text: str, *, label: bool = False) -> str:
    """The form a name and a label are compared in."""
    words = normalise_alias(text.replace("&", " and ")).split()
    if label:
        while len(words) > 1 and words[-1] in _QUALIFIERS:
            words = words[:-1]
    return " ".join(_singular(w) for w in words)


def names_of(track: dict[str, Any]) -> set[str]:
    """Every name a posting may give this track, in compared form."""
    title = str(track.get("title") or "")
    inner = re.findall(r"\(([^)]*)\)", title)
    outer = re.sub(r"\([^)]*\)", " ", title)
    names: set[str] = set()
    for phrase in [title, outer, *inner, *(str(a) for a in track.get("aliases") or [])]:
        names.add(_key(phrase))
        parts = re.split(r"\band\b|&|,", phrase)
        if len(parts) > 1:
            names.update(_key(part) for part in parts)
    stem = re.sub(r"_verbal$", "", str(track.get("round_type") or "")).replace("_", " ")
    names.add(_key(stem))
    words = [w for w in normalise_alias(outer).split() if w not in _JOINERS]
    if len(words) >= 2:
        names.add("".join(w[0] for w in words))
    names.discard("")
    return names


class Subjects:
    """M05's tracks, indexed by every name a posting may give them."""

    def __init__(self, tracks: Iterable[dict[str, Any]]):
        self._members: dict[str, list[str]] = {}
        owners: dict[str, set[str]] = {}
        for track in tracks:
            round_type = str(track.get("round_type") or "")
            if not round_type:
                continue
            self._members[round_type] = [str(c) for c in track.get("concept_ids") or []]
            for name in names_of(track):
                owners.setdefault(name, set()).add(round_type)
        self._by_name = {name: next(iter(rts)) for name, rts in owners.items() if len(rts) == 1}

    def of(self, label: str) -> str | None:
        """The track a requirement label names as a whole, or None."""
        return self._by_name.get(_key(label, label=True))

    def members(self, round_type: str) -> list[str]:
        return list(self._members.get(round_type, []))


def expand_subjects(
    labels: list[str],
    taken: set[str],
    known_ids: set[str],
    tracks: Iterable[dict[str, Any]],
) -> tuple[dict[str, list[str]], list[str]]:
    """Which of `labels` are whole subjects, and the concepts under each.

    `taken` is the labels already resolved to something (never replaced). `known_ids` is what M04 serves and `tracks`
    what M05 serves; with either empty, nothing is expanded. A subject is expanded once, under the first label that
    names it, so "Data structures and algorithms" is not also "Data structures" and "algorithms". Returns
    (label -> member ids, later labels that name a subject already covered, to drop).
    """
    expanded: dict[str, list[str]] = {}
    covered_by: dict[str, str] = {}
    redundant: list[str] = []
    if not known_ids:
        return expanded, redundant
    subjects = Subjects(tracks)
    for label in labels:
        if label in taken:
            continue
        subject = subjects.of(label)
        if subject is None:
            continue
        if subject in covered_by:
            redundant.append(label)
            continue
        members = [c for c in subjects.members(subject) if c in known_ids]
        if len(members) < 2:
            continue
        covered_by[subject] = label
        expanded[label] = members
    return expanded, redundant
