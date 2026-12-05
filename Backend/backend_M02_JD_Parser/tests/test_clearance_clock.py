"""Regression for what the deployment clearance found (WePrepare/Deployment_Analysis).

"The newest wins" in the ledger and among turn scores is decided by the
timestamps `ledger._utcnow` hands out. On Windows the wall clock ticks every
15.6 ms, so a score and its re-score could tie and the older one win:
`test_a_rescore_appends_and_the_newest_wins` failed intermittently there,
and passed on Linux CI only because that clock is finer. The stamps must
strictly increase whatever the clock's resolution.
"""

from itertools import pairwise

from backend_M02_JD_Parser import ledger


def test_ledger_timestamps_strictly_increase_even_within_one_clock_tick():
    stamps = [ledger._utcnow() for _ in range(5000)]
    assert all(a < b for a, b in pairwise(stamps))


def test_ledger_timestamps_stay_on_the_wall_clock():
    from datetime import UTC, datetime, timedelta

    assert abs(ledger._utcnow() - datetime.now(UTC)) < timedelta(seconds=1)
