"""What job postings ask for, counted across all of them, for staff.

26 December: a student added a business development posting and most of what it
asked for matched no topic we hold questions on. Nobody but that student could
see it. The owner asked for it to be reported on the platform analysis page:
this is the postings' half, and M05's `/v1/bank/coverage` is the other.

A posting is a public document, so the counts say nothing about a student; the
text of a posting is never returned, only the requirement's own words.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import Any

from pydantic import BaseModel, Field

from .extract import names_the_role

#: A student who only picked a role brought no posting: those requirements are ours.
NOT_A_POSTING = "archetype"
#: The jobs named beside a requirement.
ROLES = 3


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
    concepts = requirement.get("concept_ids") or []
    if len(concepts) == 1 and not requirement.get("subject"):
        return "topic", str(concepts[0])
    return "words", " ".join(str(requirement.get("text") or "").lower().split())


def asked_for(postings: Iterable[tuple[str, str, list[dict[str, Any]]]]) -> AskedForReport:
    """`(role_title, extracted_by, requirements)` for each posting, as stored."""
    read = 0
    words: dict[tuple[str, str], Counter[str]] = {}
    roles: dict[tuple[str, str], Counter[str]] = {}
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for role, extracted_by, requirements in postings:
        if extracted_by == NOT_A_POSTING:
            continue
        read += 1
        here: dict[tuple[str, str], dict[str, Any]] = {}
        for requirement in requirements or []:
            # Not in the posting: a student's own addition, or what the role usually needs.
            if requirement.get("source", "jd") != "jd" or not requirement.get("text"):
                continue
            # A posting read before that rule can still hold its own title as something it asks for.
            if names_the_role(str(requirement["text"]), role):
                continue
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
    return AskedForReport(postings=read, requirements=found)


__all__ = ["AskedFor", "AskedForReport", "asked_for"]
