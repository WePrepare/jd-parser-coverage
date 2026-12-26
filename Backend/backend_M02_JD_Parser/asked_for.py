"""What job postings ask for, counted across all of them, for staff.

26 December: a student added a business development posting and most of what it
asked for matched no topic we hold questions on. Nobody but that student could
see it. The owner asked for it to be reported on the platform analysis page:
this is the postings' half, and M05's `/v1/bank/coverage` is the other.

A posting is a public document, so the counts say nothing about a student; the
text of a posting is never returned, only the requirement's own words.

A posting is read once and kept, so its requirements are as old as the rules that
read it. The count reads it again (26 December: the page listed "This role offers an
excellent", and "persuasive skills" as a topic we lack weeks after we had it). What
is stored, and so a student's own plan, is not changed by this.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable
from functools import lru_cache
from typing import Any, NamedTuple

from pydantic import BaseModel, Field

from .extract import (
    _contains_phrase,
    extract_surface_forms,
    names_the_role,
    normalise_alias,
    piece_of_a_sentence,
    prose_safe_alias,
    with_parts,
)
from .normalise import for_requirements
from .subjects import Subjects

#: A student who only picked a role brought no posting: those requirements are ours.
NOT_A_POSTING = "archetype"
#: The jobs named beside a requirement.
ROLES = 3
#: "EdTech sector", "fast-paced sales environment": where the job is, not what it asks for.
_WORKPLACE = re.compile(r"\b(?:sector|industry|environment|workplace|culture|atmosphere)$", re.IGNORECASE)


class Posting(NamedTuple):
    role: str
    extracted_by: str
    #: As stored when it was read.
    requirements: list[dict[str, Any]]
    text: str = ""


class AskedFor(BaseModel):
    text: str
    #: The topics it was matched to: one, a whole subject's, or none at all.
    concept_ids: list[str] = Field(default_factory=list)
    #: How it could be tested (`classify.py`): `behavioural`, `communication`, ….
    measured_by: list[str] = Field(default_factory=list)
    postings: int
    #: The jobs that asked for it most often.
    roles: list[str] = Field(default_factory=list)


class AskedForReport(BaseModel):
    #: Postings read, whether or not they asked for anything.
    postings: int
    requirements: list[AskedFor]


def _key(requirement: dict[str, Any]) -> tuple[str, str]:
    if requirement.get("track"):
        # "OOP" and "OOPs" are one subject, however many ways postings write it.
        return "subject", str(requirement["track"])
    concepts = requirement.get("concept_ids") or []
    if len(concepts) == 1 and not requirement.get("subject"):
        return "topic", str(concepts[0])
    return "words", " ".join(str(requirement.get("text") or "").lower().split())


@lru_cache(maxsize=2048)
def _forms_today(text: str) -> tuple[str, ...]:
    return tuple(extract_surface_forms(for_requirements(text)))


def _whole(label: str, posting: Posting) -> str:
    """The label as today's rules read it: "Generation & Prospecting" was "Lead Generation & Prospecting"."""
    key = normalise_alias(label)
    forms = {normalise_alias(form): form for form in _forms_today(posting.text)} if posting.text else {}
    if key in forms:
        return label
    return next((form for said, form in forms.items() if _contains_phrase(said, key)), label)


def _still_asked(label: str, matched: bool, posting: Posting) -> bool:
    """Would the posting, read today, still be said to ask for this?"""
    if names_the_role(label, posting.role) or piece_of_a_sentence(label):
        return False
    if matched:
        return True
    if _WORKPLACE.search(label):
        return False
    key = normalise_alias(label)
    if not posting.text or key in {normalise_alias(form) for form in _forms_today(posting.text)}:
        return True
    # An ordinary word from the middle of a sentence ("process") names a skill only inside a list.
    return prose_safe_alias(label)


def _as_known_today(
    need: dict[str, Any], topics: dict[str, str | None], subjects: Subjects | None
) -> list[dict[str, Any]]:
    """The requirement with today's topics: one, a whole subject's, or both halves of "team player with
    excellent communication"."""
    label = need["text"]
    topic = None if need.get("subject") else topics.get(label)
    if topic:
        return [{**need, "concept_ids": [topic]}]
    # A label that already has its one topic is not widened to a subject because M04 is away.
    if need.get("subject") or not need.get("concept_ids"):
        track = subjects.of(label) if subjects else None
        if track:
            members = subjects.members(track) or need.get("concept_ids")
            return [{**need, "subject": True, "track": track, "concept_ids": members}]
        halves = with_parts(label)
        if halves and all(topics.get(half) for half in halves):
            return [{**need, "text": half, "concept_ids": [topics[half]]} for half in halves]
    if not need.get("subject") and not prose_safe_alias(label) and any(topics.values()):
        return [{**need, "concept_ids": []}]
    return [need]


def _read_again(
    postings: list[Posting],
    resolve: Callable[[list[str]], dict[str, str | None]] | None,
    subjects: Subjects | None,
) -> Iterable[tuple[str, list[dict[str, Any]]]]:
    """Each posting's role and what it asks for, by today's rules and today's topics."""
    stated: list[tuple[Posting, list[dict[str, Any]]]] = []
    for posting in postings:
        needs = []
        for requirement in posting.requirements or []:
            # Not in the posting: a student's own addition, or what the role usually needs.
            if requirement.get("source", "jd") != "jd" or not requirement.get("text"):
                continue
            label = str(requirement["text"])
            if not requirement.get("concept_ids"):
                label = _whole(label, posting)
            needs.append({**requirement, "text": label})
        stated.append((posting, needs))
    said = {n["text"] for _, needs in stated for n in needs if not n.get("subject")}
    labels = sorted(said.union(*(with_parts(label) for label in said)))
    topics = resolve(labels) if resolve and labels else {}
    for posting, needs in stated:
        kept = []
        for stored in needs:
            for need in _as_known_today(stored, topics, subjects):
                if _still_asked(need["text"], bool(need.get("concept_ids")), posting):
                    kept.append(need)
        yield posting.role, kept


def asked_for(
    postings: Iterable[Posting | tuple[str, str, list[dict[str, Any]]]],
    resolve: Callable[[list[str]], dict[str, str | None]] | None = None,
    subjects: Subjects | None = None,
) -> AskedForReport:
    """What the postings ask for. `resolve` matches words to topics as M04 knows them now, `subjects`
    to whole subjects as M05 holds them."""
    given = [Posting(*posting) for posting in postings]
    words: dict[tuple[str, str], Counter[str]] = {}
    roles: dict[tuple[str, str], Counter[str]] = {}
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    brought = [posting for posting in given if posting.extracted_by != NOT_A_POSTING]
    for role, requirements in _read_again(brought, resolve, subjects):
        here: dict[tuple[str, str], dict[str, Any]] = {}
        for requirement in requirements:
            here.setdefault(_key(requirement), requirement)
        for key, requirement in here.items():
            words.setdefault(key, Counter())[str(requirement["text"])] += 1
            roles.setdefault(key, Counter())[" ".join(role.split())] += 1
            latest[key] = requirement
    found = [
        AskedFor(
            text=counted.most_common(1)[0][0],
            concept_ids=[str(c) for c in latest[key].get("concept_ids") or []],
            measured_by=[str(m) for m in latest[key].get("measured_by") or []],
            postings=counted.total(),
            roles=[name for name, _ in roles[key].most_common(ROLES) if name],
        )
        for key, counted in words.items()
    ]
    found.sort(key=lambda r: (-r.postings, r.text.lower()))
    return AskedForReport(postings=len(brought), requirements=found)


__all__ = ["AskedFor", "AskedForReport", "Posting", "asked_for"]
