"""A posting pasted as one paragraph (e2e 2026-12-20, findings 34 and 35).

Portals often export a posting with no line breaks. Read by lines, the whole
posting was one line holding both "Requirements:" and "Nice to have:", so every
requirement read as a bonus, and "object-oriented programming" gave a skill
called "object".
"""

from __future__ import annotations

from backend_M02_JD_Parser import extract

POSTING = (
    "Zoho is hiring Member Technical Staff for its product engineering teams in Chennai. "
    "Responsibilities: design, build and maintain backend services in Java; write efficient SQL against "
    "large databases; debug production issues; review code and write unit tests. "
    "Requirements: B.Tech in CSE or related field, 2026 or 2027 graduates; strong data structures and "
    "algorithms; solid object-oriented programming in Java or C++; understanding of operating systems, "
    "computer networks and DBMS; good problem solving. "
    "Nice to have: experience with REST APIs, Linux, and any machine learning project. "
    "Selection: online coding test, two technical interviews and an HR round."
)


def _necessities(text: str, labels: list[str]) -> dict[str, str]:
    found = extract.locate(text, labels, resolved={}, sources={}, disjunctions={}, inferred=[])
    return {r.text: r.necessity for r in found.requirements}


def test_requirements_and_bonuses_are_told_apart_inside_one_paragraph():
    got = _necessities(
        POSTING, ["operating systems", "DBMS", "problem solving", "REST APIs", "Linux"]
    )
    assert got == {
        "operating systems": "must",
        "DBMS": "must",
        "problem solving": "must",
        "REST APIs": "could",
        "Linux": "could",
    }


def test_a_duty_alone_is_unstated_and_a_duty_also_required_is_a_must():
    got = _necessities(POSTING, ["SQL", "Java"])
    # SQL is only in the duties; Java is in the duties and again under Requirements.
    assert got == {"SQL": "should", "Java": "must"}


def test_a_neutral_inline_heading_defers_to_the_heading_above_its_line():
    text = "Nice to have:\nTools: Docker, Kubernetes\n"
    assert _necessities(text, ["Docker"]) == {"Docker": "could"}


def test_a_posting_with_one_item_per_line_reads_as_before():
    text = "Requirements:\nPython\nDocker is a plus\n\nBonus:\nGo (required)\nRust\n"
    assert _necessities(text, ["Python", "Docker", "Go", "Rust"]) == {
        "Python": "must",
        "Docker": "could",
        "Go": "must",
        "Rust": "could",
    }


def test_object_oriented_does_not_name_a_skill_called_object():
    concepts = [
        {"name": "Classes and Objects", "aliases": ["class", "object", "instance", "oop basics"]}
    ]
    assert extract.prose_surfaces(POSTING, concepts) == {}
    assert extract.scan_prose(POSTING, concepts) == set()
