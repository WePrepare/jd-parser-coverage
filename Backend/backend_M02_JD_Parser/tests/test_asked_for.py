"""What postings ask for, across all of them: staff only, counted by posting."""

from __future__ import annotations

import pytest
from backend_M02_JD_Parser.asked_for import asked_for
from backend_M02_JD_Parser.models import JobDescription


def need(text: str, *concepts: str, **extra) -> dict:
    return {"text": text, "concept_ids": list(concepts), "source": "jd", **extra}


def by_text(report) -> dict:
    return {r.text: r for r in report.requirements}


def test_a_requirement_is_counted_once_for_each_posting():
    found = by_text(
        asked_for(
            [
                ("Sales Intern", "lexicon", [need("Cold calling"), need("cold  calling")]),
                ("Inside Sales", "lexicon", [need("cold calling")]),
                ("Sales Intern", "lexicon", [need("Cold calling"), need("CRM")]),
            ]
        )
    )
    assert found["Cold calling"].postings == 3
    assert found["Cold calling"].roles == ["Sales Intern", "Inside Sales"]
    assert found["CRM"].postings == 1


def test_two_wordings_of_one_topic_are_one_requirement():
    report = asked_for(
        [
            ("Analyst", "lexicon", [need("SQL", "concept:sql_queries")]),
            ("Analyst", "lexicon", [need("SQL", "concept:sql_queries")]),
            ("Tester", "lexicon", [need("Writing queries", "concept:sql_queries")]),
        ]
    )
    assert [(r.text, r.postings, r.concept_ids) for r in report.requirements] == [
        ("SQL", 3, ["concept:sql_queries"])
    ]


def test_a_whole_subject_keeps_its_topics():
    dbms = need("DBMS", "concept:joins", "concept:indexes", subject=True)
    only = asked_for([("Developer", "lexicon", [dbms])]).requirements[0]
    assert (only.text, only.concept_ids) == ("DBMS", ["concept:joins", "concept:indexes"])


def test_only_what_a_posting_said_is_counted():
    report = asked_for(
        [
            ("Tester", "archetype", [need("Testing")]),
            ("Tester", "lexicon", [need("Added by the student", source="user"), need("Selenium")]),
            ("Tester", "lexicon", []),
        ]
    )
    assert report.postings == 2, "a picked role is not a posting; an empty one still is"
    assert [r.text for r in report.requirements] == ["Selenium"]


def test_a_jobs_own_title_is_not_counted_as_asked_for():
    needs = [need("BDI"), need("Business Development Intern"), need("referrals")]
    report = asked_for([("Business Development Intern (Inside Sales)", "lexicon", needs)])
    assert [r.text for r in report.requirements] == ["referrals"]


SALES = """Role Overview
As a Business Development Associate, you will promote our programs. This role offers an excellent
opportunity to develop sales, communication, and business development skills in the fast-growing
EdTech sector.
Key Responsibilities
Lead Generation & Prospecting
Build strong relationships with students throughout the process.
"""
#: What the page showed on 26 December for one posting: cuts made by rules that have since changed.
STORED = [
    "As a Business Development Associate",
    "This role offers an excellent",
    "opportunity to develop sales",
    "Generation & Prospecting",
    "process",
    "EdTech sector",
    "sales",
    "persuasive skills",
]


def test_an_old_reading_is_read_again_with_todays_rules():
    topics = {
        "sales": "concept:selling",
        "persuasive skills": "concept:persuasion",
        "Lead Generation & Prospecting": "concept:leads",
    }
    needs = [need(text) for text in STORED]
    needs[4] = need("process", "concept:process_vs_thread")
    posting = ("Business Development Intern", "lexicon+model", needs, SALES)
    report = asked_for([posting], lambda labels: {label: topics.get(label) for label in labels})
    assert {r.text: r.concept_ids for r in report.requirements} == {
        "sales": ["concept:selling"],
        "persuasive skills": ["concept:persuasion"],
        "Lead Generation & Prospecting": ["concept:leads"],
    }


def test_two_wordings_meet_once_the_topic_is_known():
    posting = lambda words: ("Sales", "lexicon", [need(words)], f"Skills\n{words}, Excel\n")  # noqa: E731
    report = asked_for(
        [posting("communication skills"), posting("Confident communicators")],
        lambda labels: dict.fromkeys(labels, "concept:communication"),
    )
    assert [(r.postings, r.concept_ids) for r in report.requirements] == [
        (2, ["concept:communication"])
    ]


def test_when_the_topics_cannot_be_reached_the_stored_ones_stay():
    stored = [need("SQL", "concept:sql_queries"), need("Tally")]
    report = asked_for(
        [("Accountant", "lexicon", stored, "Skills\nSQL, Tally\n")],
        lambda labels: dict.fromkeys(labels),
    )
    assert by_text(report)["SQL"].concept_ids == ["concept:sql_queries"]
    assert by_text(report)["Tally"].concept_ids == []


def test_a_header_field_is_not_a_skill():
    needs = [need("Role: Software Engineer Trainee"), need("Docker")]
    report = asked_for([("SDE", "lexicon", needs, "Skills\nDocker, Git\n")])
    assert [r.text for r in report.requirements] == ["Docker"]


def test_the_page_reads_it_and_a_student_cannot(client, session):
    session.add(
        JobDescription(
            company_name="Learnly",
            role_title="Inside Sales",
            raw_text="Do cold calling. Write to hiring@learnly.example",
            requirements=[need("cold calling", measured_by=["communication"])],
        )
    )
    session.commit()
    staff = {"X-Role": "placement_officer", "X-Candidate-Id": "desk"}
    got = client.get("/v1/jds/asked-for", headers=staff)
    assert got.status_code == 200, got.text
    assert got.json() == {
        "postings": 1,
        "requirements": [
            {
                "text": "cold calling",
                "concept_ids": [],
                "measured_by": ["communication"],
                "postings": 1,
                "roles": ["Inside Sales"],
            }
        ],
    }
    student = {"X-Role": "student", "X-Candidate-Id": "11111111-1111-4111-8111-111111111111"}
    assert client.get("/v1/jds/asked-for", headers=student).status_code == 403


@pytest.mark.parametrize("role", ["admin", "placement_officer"])
def test_both_kinds_of_staff(client, role):
    headers = {"X-Role": role, "X-Candidate-Id": "desk"}
    assert client.get("/v1/jds/asked-for", headers=headers).json() == {
        "postings": 0,
        "requirements": [],
    }
