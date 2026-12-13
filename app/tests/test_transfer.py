import json
from dataclasses import replace

import pytest

from src.db import connect
from src.loader import sync_curriculum
from src.scheduler import Rating
from src.session import PracticeSession
from src.store import Store
from src.transfer import TransferError, export_data, export_to_file, import_data, import_from_file


def test_export_import_round_trip(tmp_path, store, curriculum, clock):
    store.save_settings(replace(store.settings, daily_goal_minutes=45, theme="dark"))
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
    assert copy.settings.daily_goal_minutes == 45 and copy.settings.theme == "dark"
    assert copy.get_state(review.card.id, review.direction) == store.get_state(review.card.id, review.direction)
    assert copy.daily(copy.today()).seconds_active == 12


def test_rejects_foreign_files(tmp_path, store):
    bad = tmp_path / "bad.json"
    bad.write_text('{"hello": 1}')
    with pytest.raises(TransferError):
        import_from_file(store.conn, bad)


def test_backup_restores_checkpoint_and_legacy_backup_drops_stale_cursor(store, curriculum, clock):
    unit = store.units_in_order()[0]
    session = PracticeSession(store, unit=unit)
    session.mark_introduced(session.next_item())
    recall = session.next_item()
    session.answer(recall, session.check(recall, recall.answer))
    expected = session.next_item()
    backup = export_data(store.conn)
    with connect(":memory:") as other:
        sync_curriculum(other, curriculum)
        import_data(other, backup)
        restored = Store(other, clock=clock)
        item = PracticeSession(restored, unit=unit).next_item()
        assert (item.kind, item.card) == (expected.kind, expected.card)

        backup["version"] = 2
        del backup["batch_cards"], backup["unit_navigation"]
        import_data(other, backup)
        assert restored.resume_point(unit.id) is None
        assert restored.batch(unit.id) == []


def test_daily_goal_is_always_on_and_moves_in_five_minute_steps(store):
    from dataclasses import replace
    from src.settings import load_settings, Settings
    for given, expected in ((None, 30), (0, 5), (1, 5), (22, 20), (23, 25), (45, 45), (9999, 600)):
        saved = store.save_settings(replace(store.settings, daily_goal_minutes=given))
        assert saved.daily_goal_minutes == expected
    store.conn.execute("UPDATE settings SET value = 'null' WHERE key = 'daily_goal_minutes'")
    store.conn.commit()
    assert load_settings(store.conn).daily_goal_minutes == 30  # an old "off" becomes the default
    assert Settings().daily_goal_minutes == 30
