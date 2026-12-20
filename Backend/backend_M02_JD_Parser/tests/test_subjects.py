"""A posting that names a whole subject is grounded in the topics of M05's track (e2e 2026-12-20, row 37).

The tracks below have the shape `GET /v1/bank/tracks` serves. Nothing in M02 lists a subject's topics or names:
both come from M05, so these tests build their own tracks rather than read a table.
"""

from __future__ import annotations

from backend_M02_JD_Parser import extract, router
from backend_M02_JD_Parser.router import subject_mastery
from backend_M02_JD_Parser.subjects import Subjects, expand_subjects, names_of


def _ids(prefix: str, n: int) -> list[str]:
    return [f"concept:{prefix}_{i}" for i in range(n)]


TRACKS = [
    {
        "round_type": "os_verbal",
        "title": "Operating systems",
        "aliases": [],
        "concept_ids": _ids("os", 12),
    },
    {
        "round_type": "dbms_verbal",
        "title": "Databases (DBMS and SQL)",
        "aliases": ["database management systems"],
        "concept_ids": _ids("db", 12),
    },
    {
        "round_type": "cn_verbal",
        "title": "Computer networks",
        "aliases": ["computer networking", "networking"],
        "concept_ids": _ids("cn", 13),
    },
    {
        "round_type": "dsa_verbal",
        "title": "Data structures and algorithms",
        "concept_ids": _ids("dsa", 55),
    },
    {"round_type": "ml_verbal", "title": "Machine learning", "concept_ids": _ids("ml", 9)},
]
ALL_IDS = {c for t in TRACKS for c in t["concept_ids"]}
SUBJECTS = Subjects(TRACKS)


def test_a_subject_is_recognised_by_the_names_postings_use():
    assert SUBJECTS.of("Operating systems") == "os_verbal"
    assert SUBJECTS.of("operating system") == "os_verbal"
    assert SUBJECTS.of("OS") == "os_verbal"
    assert SUBJECTS.of("OS concepts") == "os_verbal"
    assert SUBJECTS.of("DBMS") == "dbms_verbal"
    assert SUBJECTS.of("Databases") == "dbms_verbal"
    assert SUBJECTS.of("Database Management Systems") == "dbms_verbal"
    assert SUBJECTS.of("Computer Networks") == "cn_verbal"
    assert SUBJECTS.of("networking") == "cn_verbal"
    assert SUBJECTS.of("Data Structures & Algorithms") == "dsa_verbal"
    assert SUBJECTS.of("DSA") == "dsa_verbal"
    assert SUBJECTS.of("algorithms") == "dsa_verbal"


def test_the_names_come_from_the_track_itself():
    names = names_of({"round_type": "dbms_verbal", "title": "Databases (DBMS and SQL)"})
    assert {"database", "dbm", "sql"} <= names
    assert "os" in names_of({"round_type": "os_verbal", "title": "Operating systems"})
    # A track M05 adds tomorrow is a subject here the same day.
    new = Subjects(
        [{"round_type": "rust_verbal", "title": "Rust", "concept_ids": ["concept:a", "concept:b"]}]
    )
    assert new.of("Rust") == "rust_verbal"


def test_a_topic_inside_a_subject_is_not_the_subject():
    assert SUBJECTS.of("Deadlocks") is None
    assert SUBJECTS.of("operating systems internals") is None
    assert SUBJECTS.of("Python") is None


def test_a_name_two_tracks_share_names_neither():
    both = Subjects(
        [
            {
                "round_type": "a_verbal",
                "title": "Systems (SQL)",
                "concept_ids": ["concept:x", "concept:y"],
            },
            {
                "round_type": "b_verbal",
                "title": "Data (SQL)",
                "concept_ids": ["concept:z", "concept:w"],
            },
        ]
    )
    assert both.of("SQL") is None


def test_a_subject_expands_to_the_topics_m04_serves():
    expanded, redundant = expand_subjects(["Operating systems"], set(), ALL_IDS, TRACKS)
    assert expanded["Operating systems"] == _ids("os", 12)
    assert redundant == []


def test_a_topic_the_ontology_no_longer_has_is_dropped_not_invented():
    gone = _ids("os", 12)[0]
    expanded, _ = expand_subjects(["Operating systems"], set(), ALL_IDS - {gone}, TRACKS)
    assert gone not in expanded["Operating systems"]


def test_nothing_is_guessed_when_m04_or_m05_is_unreachable():
    assert expand_subjects(["Operating systems", "DBMS"], set(), set(), TRACKS) == ({}, [])
    assert expand_subjects(["Operating systems", "DBMS"], set(), ALL_IDS, []) == ({}, [])


def test_a_label_that_already_resolved_is_left_alone():
    expanded, _ = expand_subjects(["DBMS"], {"DBMS"}, ALL_IDS, TRACKS)
    assert expanded == {}


def test_a_subject_named_twice_is_expanded_once():
    labels = ["Data structures and algorithms", "Data structures", "algorithms"]
    expanded, redundant = expand_subjects(labels, set(), ALL_IDS, TRACKS)
    assert list(expanded) == ["Data structures and algorithms"]
    assert redundant == ["Data structures", "algorithms"]


def test_the_requirement_is_grounded_in_the_topics():
    text = "Requirements: operating systems, Python."
    members = _ids("os", 12)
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


def test_the_tracks_are_asked_of_m05_once_and_kept_for_a_while(monkeypatch):
    calls = []

    class Answer:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return b'{"tracks": [{"round_type": "os_verbal", "title": "Operating systems"}]}'

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        return Answer()

    monkeypatch.setattr(router, "_TRACKS", None)
    monkeypatch.setattr(router, "_m05_url", lambda: "http://m05.test")
    monkeypatch.setattr(router.urllib.request, "urlopen", fake_urlopen)
    assert router.get_m05_tracks()[0]["round_type"] == "os_verbal"
    router.get_m05_tracks()
    assert calls == ["http://m05.test/v1/bank/tracks"]


def test_with_m05_away_there_are_no_tracks(monkeypatch):
    monkeypatch.setattr(router, "_TRACKS", None)
    monkeypatch.setattr(router, "_m05_url", lambda: None)
    assert router.get_m05_tracks() == []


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


def test_a_posting_s_subject_is_grounded_through_the_parse_route(client, m04, monkeypatch):
    os_ids, db_ids = _ids("os", 4), _ids("db", 4)
    concepts = [{"id": c, "name": c, "aliases": []} for c in os_ids + db_ids]
    m04.up(concepts=concepts, resolved={})
    tracks = [
        {"round_type": "os_verbal", "title": "Operating systems", "concept_ids": os_ids},
        {"round_type": "dbms_verbal", "title": "Databases (DBMS and SQL)", "concept_ids": db_ids},
    ]
    monkeypatch.setattr(router, "get_m05_tracks", lambda: tracks)
    body = client.post(
        "/v1/jds/parse",
        json={
            "company_name": "Acme",
            "role_title": "Software Engineer",
            "raw_text": "Requirements:\n- Operating systems\n- DBMS\n- Kubernetes\n",
        },
    ).json()
    by_text = {r["text"]: r for r in body["requirements"]}
    assert (
        by_text["Operating systems"]["subject"]
        and by_text["Operating systems"]["concept_ids"] == os_ids
    )
    assert by_text["DBMS"]["subject"] and by_text["DBMS"]["concept_ids"] == db_ids
    assert "Operating systems" not in body["unresolved_skills"]
