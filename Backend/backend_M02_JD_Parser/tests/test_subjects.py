"""A posting that names a whole subject (e2e 2026-12-20, finding 37).

"Operating systems", "computer networks", "DBMS" and "data structures and algorithms" are the platform's own interview
tracks, but M04's ontology holds the topics under them, not a concept that size. The requirement is grounded in those
topics instead of reading "no concept yet".
"""

from __future__ import annotations

from backend_M02_JD_Parser import extract
from backend_M02_JD_Parser.router import subject_mastery
from backend_M02_JD_Parser.subjects import SUBJECT_CONCEPTS, expand_subjects, subject_of

ALL_IDS = {c for members in SUBJECT_CONCEPTS.values() for c in members}


def test_the_four_subjects_are_recognised_by_the_names_postings_use():
    assert subject_of("Operating systems") == "os"
    assert subject_of("operating system") == "os"
    assert subject_of("DBMS") == "dbms"
    assert subject_of("Computer Networks") == "cn"
    assert subject_of("Data Structures & Algorithms") == "dsa"
    assert subject_of("DSA") == "dsa"


def test_a_topic_inside_a_subject_is_not_the_subject():
    assert subject_of("Deadlocks") is None
    assert subject_of("operating systems internals") is None
    assert subject_of("Python") is None


def test_no_concept_is_in_two_subjects():
    seen: set[str] = set()
    for members in SUBJECT_CONCEPTS.values():
        assert not seen & set(members)
        seen |= set(members)


def test_a_subject_expands_to_the_topics_m04_serves():
    expanded, redundant = expand_subjects(["Operating systems"], taken=set(), known_ids=ALL_IDS)
    assert expanded["Operating systems"] == list(SUBJECT_CONCEPTS["os"])
    assert redundant == []


def test_a_topic_the_ontology_no_longer_has_is_dropped_not_invented():
    gone = SUBJECT_CONCEPTS["os"][0]
    expanded, _ = expand_subjects(["Operating systems"], taken=set(), known_ids=ALL_IDS - {gone})
    assert gone not in expanded["Operating systems"]


def test_nothing_is_guessed_when_m04_is_unreachable():
    assert expand_subjects(["Operating systems", "DBMS"], taken=set(), known_ids=set()) == ({}, [])


def test_a_label_that_already_resolved_is_left_alone():
    expanded, _ = expand_subjects(["DBMS"], taken={"DBMS"}, known_ids=ALL_IDS)
    assert expanded == {}


def test_a_subject_named_twice_is_expanded_once():
    labels = ["Data structures and algorithms", "Data structures", "algorithms"]
    expanded, redundant = expand_subjects(labels, taken=set(), known_ids=ALL_IDS)
    assert list(expanded) == ["Data structures and algorithms"]
    assert redundant == ["Data structures", "algorithms"]


def test_the_requirement_is_grounded_in_the_topics():
    text = "Requirements: operating systems, Python."
    members = list(SUBJECT_CONCEPTS["os"])
    found = extract.locate(
        text,
        ["operating systems", "Python"],
        resolved={"operating systems": members[0]},
        sources={"operating systems": "m04"},
        subjects={"operating systems": members},
    )
    os_req = next(r for r in found.requirements if r.text == "operating systems")
    assert os_req.subject and os_req.grounded and os_req.concept_ids == members
    python = next(r for r in found.requirements if r.text == "Python")
    assert not python.subject and python.concept_ids == []


def test_a_subject_is_read_across_its_measured_topics():
    members = ["a", "b", "c", "d"]
    rows = {
        "a": {"mastery_p": 0.8, "se_effective": 0.05},
        "b": {"mastery_p": 0.4, "se_effective": 0.05},
    }
    mastery, confidence = subject_mastery(members, rows)
    assert round(mastery, 2) == 0.6
    # Half the subject measured: the confidence is halved, so a thin read cannot pass as a finding.
    full, _ = subject_mastery(["a", "b"], rows)[1], None
    assert confidence is not None and full is not None and confidence < full


def test_a_subject_with_nothing_measured_is_not_measured():
    assert subject_mastery(["a", "b"], {}) == (None, None)
