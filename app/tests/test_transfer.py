import json
from dataclasses import replace

import pytest

from src.db import connect
from src.loader import sync_curriculum
from src.scheduler import Rating
from src.session import PracticeSession
from src.store import Store
from src.transfer import TransferError, export_to_file, import_from_file


def test_export_import_round_trip(tmp_path, store, curriculum, clock):
    store.save_settings(replace(store.settings, daily_goal_minutes=45, strictness="strict"))
    session = PracticeSession(store)
    item = session.next_item()
    session.mark_introduced(item)
    clock.advance(70)
    review = session.next_item()
    session.rate(review, Rating.GOOD, session.check(review, review.answer), 1200, active_seconds=12)

    out = tmp_path / "export.json"
    export_to_file(store.conn, out)
    data = json.loads(out.read_text())
    assert len(data["review_state"]) == 2 and len(data["review_log"]) == 1

    other = connect(tmp_path / "other.sqlite3")
    sync_curriculum(other, curriculum)
    report = import_from_file(other, out)
    assert (report.states, report.logs, report.days, report.skipped) == (2, 1, 1, 0)
    copy = Store(other, clock=clock)
    assert copy.settings.daily_goal_minutes == 45 and copy.settings.strictness == "strict"
    assert copy.get_state(review.card.id, review.direction) == store.get_state(review.card.id, review.direction)
    assert copy.daily(copy.today()).seconds_active == 12


def test_rejects_foreign_files(tmp_path, store):
    bad = tmp_path / "bad.json"
    bad.write_text('{"hello": 1}')
    with pytest.raises(TransferError):
        import_from_file(store.conn, bad)
