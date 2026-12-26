"""26 December: a business development posting, as a PDF gives it.

A student added one for a drive in six days. The page said the job asks for
"BDI", "As a Business Development Associate", "This role offers an excellent" and
"process", the last one mapped to operating-system processes, and planned three
questions on it. The company here is made up; the shape is the real one's.
"""

from __future__ import annotations

import pytest
from backend_M02_JD_Parser.extract import (
    _is_sub_heading,
    extract_surface_forms,
    names_the_role,
    piece_of_a_sentence,
    prose_safe_alias,
    prose_surfaces,
)
from backend_M02_JD_Parser.propose import prose_of

POSTING = """Job Description – Business Development Intern (BDI)
Internship Role – Business Development Intern (Inside Sales)
Location: Bangalore (Work from Office)

Role Overview
As a Business Development Associate, you will play a key role in promoting our internship
programs and converting potential students into enrollments. This role offers an excellent
opportunity to develop sales, communication, and business development skills in the fast-growing
EdTech sector.
Key Responsibilities
Lead Generation & Prospecting
Identify potential students through cold calling, referrals, and digital leads.
Conduct market research to identify new student segments and opportunities.
Relationship Management
Build strong relationships with students and maintain engagement throughout the process.
"""
ROLE = "Business Development Intern"


def forms(text: str = POSTING) -> list[str]:
    return [f for f in extract_surface_forms(text) if not names_the_role(f, ROLE)]


def test_a_paragraph_is_not_cut_into_requirements():
    assert forms() == ["Lead Generation & Prospecting", "referrals", "digital leads"]


def test_the_paragraph_goes_to_the_model_instead():
    read = prose_of(POSTING)
    assert "This role offers an excellent" in read
    assert "opportunity to develop sales, communication" in read


@pytest.mark.parametrize("label", [ROLE, "business development intern", "BDI"])
def test_the_jobs_own_title_is_not_something_it_asks_for(label):
    assert names_the_role(label, ROLE)
    # Typed with what follows it on the posting, it is still the title (26 Dec live run).
    for typed in (f"{ROLE} (Inside Sales)", f"{ROLE} - Summer 2027", f"{ROLE}, Bangalore"):
        assert names_the_role(label, typed)


def test_what_follows_the_title_is_still_something_it_asks_for():
    assert not names_the_role("Inside Sales", f"{ROLE} (Inside Sales)")
    assert not names_the_role("Sales", "Sales (Inside)")
    assert not names_the_role("SQL", "SQL, Reporting")


@pytest.mark.parametrize("label", ["Business Development", "SQL", "B", ""])
def test_anything_else_is(label):
    assert not names_the_role(label, ROLE)
    assert not names_the_role("SQL", "")


def test_the_process_of_enrolling_is_not_an_operating_systems_topic():
    process = {"name": "Processes and Threads", "aliases": ["process", "thread"]}
    selling = {"name": "Negotiation and Persuasion", "aliases": ["negotiation", "cold calling"]}
    found = prose_surfaces(POSTING, [process, selling])
    assert found == {"Negotiation and Persuasion": "cold calling"}
    assert not prose_safe_alias("process") and prose_safe_alias("operating system processes")


def test_a_skills_list_is_still_read():
    text = "Skills\nPython, Java, SQL, operating systems\n- You should know Docker and Kubernetes\n"
    assert {"Python", "Java", "SQL", "operating systems"} <= set(extract_surface_forms(text))
    assert {"Docker", "Kubernetes"} <= set(
        extract_surface_forms("Requirements\n- Experience with Docker and Kubernetes\n")
    )


def test_a_list_after_a_paragraph_is_still_read():
    text = "Requirements\nWe want people who learn\nand who care.\nPython, SQL, Excel\n"
    assert extract_surface_forms(text) == ["Python", "SQL", "Excel"]


@pytest.mark.parametrize(
    ("line", "title"),
    [
        ("Lead Generation & Prospecting", True),
        ("Sales Conversion", True),
        ("- Design AI Systems", False),
        ("Build and orchestrate multi-agent AI systems", False),
        ("Identify potential students through cold calling.", False),
        ("Python", False),
    ],
)
def test_a_title_among_duties_keeps_its_first_word(line, title):
    assert _is_sub_heading(line) is title


@pytest.mark.parametrize(
    ("label", "piece"),
    [
        ("As a Business Development Associate", True),
        ("This role offers an excellent", True),
        ("opportunity to develop sales", True),
        ("Role: Software Engineer Trainee", True),
        ("Software as a service", False),
        ("Role based access control", False),
        ("IT support", False),
        ("Weka", False),
        ("Lead Generation & Prospecting", False),
    ],
)
def test_a_piece_of_a_sentence_is_not_a_skill(label, piece):
    assert piece_of_a_sentence(label) is piece
