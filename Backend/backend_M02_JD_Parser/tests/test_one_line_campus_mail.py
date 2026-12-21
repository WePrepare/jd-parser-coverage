"""A placement mail that puts each list on one line (21 Dec live run, rows 53-54).

The student pasted this posting and was told it asked for "AI" and nothing
else: the skills line was not read, the eligibility line was read as skills,
"CSE (AI)" cut the branch list short, and "no standing arrears" became a rule
about arrears ever held. Each test below failed on the code before the fix.
"""

from __future__ import annotations

from backend_M02_JD_Parser.extract import (
    EligibilityCriteria,
    extract_eligibility,
    extract_surface_forms,
    necessity_at,
)
from backend_M02_JD_Parser.match import _branch_verdict, _branches_of

POSTING = """Subject: Campus Placement Drive 2026-27 | Member Technical Staff

Dear Students,
The company will visit campus on 8 January 2027 for the role of Member Technical Staff.

Eligibility: B.Tech CSE / CSE (AI) / ECE, 2027 batch. Minimum 7.0 CGPA, no standing arrears.
CTC: 8.4 LPA. Service agreement: none.

Selection process:
1. Online test: aptitude and C/Java programming (90 minutes)
2. Technical interview: data structures, OOP, DBMS, operating systems, computer networks
3. HR interview

Skills required: strong problem solving in Java or C++, data structures and algorithms, object oriented design, SQL and DBMS, basic operating systems concepts. Good to have: web development (JavaScript, REST APIs).

Regards,
Placement Cell
"""


def test_a_skills_label_in_either_word_order_opens_the_list():
    got = extract_surface_forms(POSTING)
    for want in ("Java", "C++", "SQL", "DBMS", "web development", "JavaScript", "REST APIs"):
        assert want in got, (want, got)


def test_a_branch_list_is_not_a_skill():
    assert "AI" not in extract_surface_forms(POSTING)


def test_a_second_label_on_the_line_leaves_the_item():
    line = "Requirements: SQL and DBMS. Good to have: web development (JavaScript, REST APIs).\n"
    got = extract_surface_forms(line)
    assert "web development" in got, got
    assert not any(":" in label or "\x01" in label for label in got), got


# The two below held before the fix too. They guard what the fix must not
# break: necessity is read per inline label, and a degree phrase stays whole.
def test_good_to_have_on_the_same_line_is_still_could():
    assert necessity_at(POSTING, POSTING.index("JavaScript")) == "could"


def test_a_bracketed_specialisation_keeps_the_branch_list_whole():
    assert extract_eligibility(POSTING).allowed_branches == ["CSE", "AIML", "ECE"]


def test_a_standing_arrear_is_an_active_one():
    criteria = extract_eligibility(POSTING)
    assert criteria.max_backlogs_active == 0
    assert criteria.max_backlogs_history is None


def test_a_specialised_degree_answers_for_its_specialisation():
    degree = "B.Tech Computer Science and Engineering (Artificial Intelligence)"
    assert _branches_of(degree) == ["CSE", "AIML"]
    verdict = _branch_verdict(EligibilityCriteria(allowed_branches=["AIML"]), _branches_of(degree))
    assert verdict is not None and verdict.state == "meets"


def test_a_degree_phrase_in_the_eligibility_line_is_not_a_skill():
    got = extract_surface_forms("Eligibility: 7.0 CGPA, 2027 batch, B.E/B.Tech only.\n")
    assert not any(label.startswith("B.") for label in got), got
