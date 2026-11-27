from src.scheduler import (
    DAY, MIN_EASE, RELEARN_SECONDS, CardState, Rating, format_interval, introduce, schedule,
)

NOW = 1_800_000_000.0


def test_again_comes_back_within_minutes():
    state = schedule(introduce(CardState(), NOW), Rating.AGAIN, NOW)
    assert state.due_at == NOW + RELEARN_SECONDS
    assert state.interval_days == 0 and state.reps == 0
    assert state.lapses == 0  # failing a brand-new card is not a lapse


def test_good_progression_follows_sm2():
    s = introduce(CardState(), NOW)
    s = schedule(s, Rating.GOOD, NOW)
    assert s.interval_days == 1
    s = schedule(s, Rating.GOOD, NOW)
    assert s.interval_days == 6
    s = schedule(s, Rating.GOOD, NOW)
    assert s.interval_days == round(6 * 2.5)
    assert s.due_at == NOW + s.interval_days * DAY
    assert s.reps == 3


def test_ratings_order_intervals():
    s = CardState(ease=2.5, interval_days=10, due_at=NOW, reps=3)
    intervals = [schedule(s, r, NOW).interval_days for r in (Rating.HARD, Rating.GOOD, Rating.EASY)]
    assert intervals == sorted(intervals) and len(set(intervals)) == 3


def test_ease_changes_and_floor():
    s = CardState(ease=2.5, interval_days=10, due_at=NOW, reps=3)
    assert schedule(s, Rating.EASY, NOW).ease > 2.5
    assert schedule(s, Rating.GOOD, NOW).ease == 2.5
    assert schedule(s, Rating.HARD, NOW).ease < 2.5
    low = CardState(ease=MIN_EASE, interval_days=10, due_at=NOW, reps=3)
    assert schedule(low, Rating.AGAIN, NOW).ease == MIN_EASE


def test_lapse_after_graduation():
    s = CardState(ease=2.5, interval_days=15, due_at=NOW, reps=3, lapses=1)
    failed = schedule(s, Rating.AGAIN, NOW)
    assert failed.lapses == 2 and failed.reps == 0 and failed.interval_days == 0
    assert schedule(failed, Rating.GOOD, NOW).interval_days == 1


def test_early_success_keeps_schedule_but_failure_reschedules():
    s = CardState(ease=2.5, interval_days=6, due_at=NOW + 3 * DAY, reps=2)
    kept = schedule(s, Rating.EASY, NOW, early=True)
    assert (kept.due_at, kept.interval_days, kept.reps, kept.ease) == (s.due_at, 6, 2, 2.5)
    assert schedule(s, Rating.AGAIN, NOW, early=True).due_at == NOW + RELEARN_SECONDS


def test_format_interval():
    assert format_interval(60) == "1m"
    assert format_interval(DAY) == "1d"
    assert format_interval(60 * DAY) == "2mo"
    assert format_interval(365 * DAY) == "1y"
