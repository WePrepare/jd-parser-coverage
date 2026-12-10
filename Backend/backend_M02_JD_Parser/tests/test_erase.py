"""Erasing a student (2026-12-10): Settings' "Delete everything" reaches M02.

It called only M04, and every saved job stayed here with its tailored wording and decisions.
These pin what the erase removes, that the shared parse stays, and who may ask.
"""

from __future__ import annotations

import uuid

from backend_M02_JD_Parser.models import JobDescription
from backend_M02_JD_Parser.workspace import JdWorkspace
from sqlmodel import select


def _save(session, who: uuid.UUID, jd_id: uuid.UUID) -> None:
    session.add(JdWorkspace(candidate_id=who, jd_id=jd_id, title="Backend at Zoho"))
    session.commit()


def _jd(session) -> uuid.UUID:
    jd = JobDescription(
        company_name="Zoho",
        role_title="Backend engineer",
        raw_text="Python, SQL.",
        content_sha256=uuid.uuid4().hex,
    )
    session.add(jd)
    session.commit()
    return jd.id


def _student(who: uuid.UUID) -> dict[str, str]:
    return {"X-Role": "student", "X-Candidate-Id": str(who)}


def _saved(session, who: uuid.UUID) -> int:
    return len(session.exec(select(JdWorkspace).where(JdWorkspace.candidate_id == who)).all())


def test_a_student_erases_every_saved_job(client, session):
    me, other = uuid.uuid4(), uuid.uuid4()
    jd = _jd(session)
    _save(session, me, jd)
    _save(session, other, jd)

    response = client.delete(f"/v1/jds/candidate/{me}", headers=_student(me))

    assert response.status_code == 200, response.text
    assert response.json()["module"] == "M02"
    assert response.json()["deleted"] == {"jd_workspaces": 1}
    session.expire_all()
    assert _saved(session, me) == 0
    assert _saved(session, other) == 1, "another student's saved job went too"
    assert session.get(JobDescription, jd) is not None, "the shared parse went with it"


def test_nobody_else_may_erase_a_student(client, session):
    me = uuid.uuid4()
    _save(session, me, _jd(session))
    stranger = client.delete(f"/v1/jds/candidate/{me}", headers=_student(uuid.uuid4()))
    officer = client.delete(
        f"/v1/jds/candidate/{me}", headers={"X-Role": "placement_officer", "X-Candidate-Id": "po"}
    )
    assert stranger.status_code == 403
    assert officer.status_code == 403
    session.expire_all()
    assert _saved(session, me) == 1
