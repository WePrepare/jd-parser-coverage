# M02 · JD Parser and Coverage Planner

What a job is actually asking for, and where the student stands against it. A pasted JD becomes the configuration for everything downstream: the requirements, the student's gap against them, and the question budget the mock spends closing it.

| | |
|---|---|
| Ports | API 8102 · web 5202 ([PORTS.txt](PORTS.txt)) |
| Spec | [plan_in_depth/M02_JD_Parser.md](plan_in_depth/M02_JD_Parser.md) |

No API key is needed and no model is called in this milestone. The scan is a word-boundary match over an ontology, and the gap is arithmetic.

## Run

```bat
start_jd.bat
cd Backend && python -m pytest
```

## Endpoints

| Endpoint | What it does |
|---|---|
| `POST /v1/jds/parse` | Word-boundary scan of the JD text against M04's ontology, resolving each hit to a `concept_id` |
| `GET /v1/jds/{id}` | The stored JD |
| `GET /v1/jds/{id}/coverage/{candidate_id}` | Per-requirement state and gap severity against M04's mastery |
| `GET /v1/deps` | Which upstreams are up and what breaks when they are not |
| `GET /health` | |

The spec's section 7 names `POST /v1/jds` and `GET /v1/jds/{id}/gap`. Nothing consumes either yet, so settle the names before M05 or M06 writes against them.

## This module never fabricates

- **A missing measurement is `null`, never `0.0`.** With M04 unreachable, the score is `null`, the state is `not_measured`, severity is `0.6` (we don't know, so we should probe) and `degraded` names M04. A JD with no mappable requirements gives `unmeasurable` requirements (EC-2.8) outside the score, not full coverage.
- **A guessed `concept_id` is labelled.** With M04 down, a five-entry fallback table is used and each label carries `concept_source: "offline_fallback"`.

## Not built

Of 16 functional requirements, 2 are met (FR-2.5 concept mapping and FR-2.7 per-requirement gap) and FR-2.1 is partly met (pasted text only). The rest is absent rather than stubbed, so no caller can write against a placeholder. In rough order of what each blocks:

| Missing | Blocks |
|---|---|
| Role archetype (FR-2.6) | M15's role matching, which still runs on its fallback. The highest-value item here |
| `CoveragePlan` (FR-2.8, 2.9) | M06 has nothing to configure a mock with: no question budget, round mix or `uncovered` list |
| Requirement structure (FR-2.2) | No `kind`, `necessity`, `weight` or `span`, so "Good knowledge of DSA" and "Bonus: Docker" weigh the same |
| Disjunction groups (FR-2.3) | "Java/Python/C++" counts as three requirements, so a Python-only student looks 33% qualified |
| Eligibility (FR-2.4, 2.15) | CGPA cutoffs, backlogs, bond and package |
| Coverage ledger (FR-2.11) | M19 has no coverage report |
| JD hash cache (FR-2.12) | The same campus JD is parsed once per student |
| Role-only mode (FR-2.14) | A student with no drive scheduled can't use the module |

The scan also skips the spec's normalisation and structured extraction, so a 40-word campus JD (the median case) yields only whichever of five concepts appear literally.

## Tailor a resume to a job

Every posting a student reads is saved for them (renamable, deletable, listed first on `/jd`) with the resume they chose, a tailored copy of it held by M01 (so the uploaded resume is never changed), the suggestions they turned down and the file name they want (`workspace.py`).

`/jds/:jdId/tailor` is the workspace: what the posting asks for and what to change (`tailoring.py`), and the copy line by line with its real PDF (M01's components, mounted from `@ai/m01`). Every suggestion carries its reason (what changes, why, the posting's own line and what it improves) and never adds a fact: a requirement the resume doesn't show is asked about, not inserted. Tags on lines trace a claim onto the PDF beside the posting's words.

Standalone, `@ai/m01` resolves to `../resume-ingestion` (checked out beside this repo) and `/v1/resumes` is proxied to M01 on :8101.

## Frontend

Two screens on `:5202`, matching what the backend provides. `src/api.ts` has one hook per endpoint. Coverage rows use `MasteryBar` from `@ai/core`, so "not measured" looks different from "weak". The screens don't invent an ordering, don't pick a "biggest gap", and name unbuilt controls (company picker, role picker, campus-drive chips) instead of rendering dead buttons.

## Layout

```
module.json                   manifest: ports, upstreams, feeds (read at request time to probe M04)
dependencies.txt              the same facts for humans
Backend/backend_M02_JD_Parser/
  app.py                      FastAPI app, SQLite, /health
  router.py                   every endpoint and the M04 client
  models.py                   JobDescription
  tests/
Backend/seed.py               two seeded JDs
Frontend/frontend_M02_JD_Parser/src/
  api.ts                      one hook per endpoint
  types.ts                    only fields the API sends
  components/                 ParsePage, JdPage, CoveragePanel, DepsPage
scripts/                      launcher engine
start_jd.bat                  this module
start_all.bat                 plus any sibling repo checked out next door
```

## Conventions

- `module.json` and `dependencies.txt` state one fact in two files. Edit both.
- Every declared upstream needs a `base_url`. An empty one disables the upstream silently.
- The sibling folder name must match the repo URL's last path segment, or `start_all.bat` skips a running module silently.
- `not_measured` is a state, not a zero.
- Run `ruff check .` before committing.
