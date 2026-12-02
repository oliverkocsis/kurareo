from src.checker import CheckResult, Status
from src.scheduler import (
    DAY, LEECH_LAPSES, RELEARN_SECONDS, CardState, Rating, introduce,
    next_interval, retrievability, schedule,
)
from src.session import rating_for

NOW = 1_800_000_000.0


def graduated(stability=10.0, difficulty=5.0, lapses=0, reps=3):
    return CardState(stability=stability, difficulty=difficulty, interval_days=round(stability),
                     due_at=NOW, reps=reps, lapses=lapses, last_reviewed_at=NOW - stability * DAY)


def test_recall_is_90_percent_at_one_stability():
    assert abs(retrievability(10, 10) - 0.9) < 1e-9
    assert abs(next_interval(10, 0.9) - 10) < 1e-9
    assert next_interval(10, 0.8) > 10 > next_interval(10, 0.95)


def test_again_comes_back_within_minutes():
    state = schedule(introduce(CardState(), NOW), Rating.AGAIN, NOW)
    assert state.due_at == NOW + RELEARN_SECONDS
    assert state.interval_days == 0 and state.reps == 0
    assert state.lapses == 0  # failing a brand-new card is not a lapse
    assert state.stability > 0 and state.difficulty > 0


def test_first_success_uses_initial_stability_by_rating():
    s = introduce(CardState(), NOW)
    days = {r: schedule(s, r, NOW).interval_days for r in (Rating.HARD, Rating.GOOD, Rating.EASY)}
    assert days[Rating.HARD] < days[Rating.GOOD] < days[Rating.EASY]
    assert days[Rating.GOOD] == 3  # default FSRS: first Good review is about 3 days


def test_good_reviews_grow_intervals_and_hit_target():
    s = schedule(introduce(CardState(), NOW), Rating.GOOD, NOW)
    t = NOW
    last = s.interval_days
    for _ in range(4):
        t = s.due_at
        s = schedule(s, Rating.GOOD, t)
        assert s.interval_days > last * 1.5
        last = s.interval_days
    assert s.reps == 5 and s.due_at == t + s.interval_days * DAY


def test_ratings_order_intervals():
    s = graduated()
    intervals = [schedule(s, r, NOW).interval_days for r in (Rating.HARD, Rating.GOOD, Rating.EASY)]
    assert intervals[0] < intervals[1] < intervals[2]


def test_difficulty_moves_with_rating_and_stays_in_range():
    s = graduated(difficulty=5)
    assert schedule(s, Rating.HARD, NOW).difficulty > 5
    assert schedule(s, Rating.EASY, NOW).difficulty < 5
    hard = graduated(difficulty=10)
    assert schedule(hard, Rating.AGAIN, NOW).difficulty <= 10
    easy = graduated(difficulty=1)
    assert schedule(easy, Rating.EASY, NOW).difficulty >= 1


def test_harder_cards_grow_slower():
    easy, hard = graduated(difficulty=2), graduated(difficulty=9)
    assert schedule(easy, Rating.GOOD, NOW).stability > schedule(hard, Rating.GOOD, NOW).stability


def test_lapse_cuts_stability_and_counts():
    s = graduated(stability=40, lapses=1)
    failed = schedule(s, Rating.AGAIN, NOW)
    assert failed.lapses == 2 and failed.reps == 0 and failed.interval_days == 0
    assert failed.stability < 40 * 0.5
    again = schedule(failed, Rating.GOOD, NOW + RELEARN_SECONDS)
    assert again.interval_days >= 1 and abs(again.stability - failed.stability) < 1e-3  # relearned, not boosted
    assert again.interval_days < 20


def test_repeated_lapses_flag_a_leech():
    assert not graduated(lapses=LEECH_LAPSES - 1).leech
    s = graduated(lapses=LEECH_LAPSES - 1)
    assert schedule(s, Rating.AGAIN, NOW).leech


def test_lower_retention_gives_longer_intervals():
    s = graduated()
    assert schedule(s, Rating.GOOD, NOW, retention=0.8).interval_days > \
        schedule(s, Rating.GOOD, NOW, retention=0.95).interval_days


def test_late_review_earns_more_stability_than_on_time():
    on_time = graduated()
    late = CardState(**{**on_time.__dict__, "last_reviewed_at": NOW - 30 * DAY})
    assert schedule(late, Rating.GOOD, NOW).stability > schedule(on_time, Rating.GOOD, NOW).stability


def test_schedule_is_deterministic():
    s = graduated(stability=25)
    assert schedule(s, Rating.GOOD, NOW) == schedule(s, Rating.GOOD, NOW)


def test_early_success_keeps_schedule_but_failure_reschedules():
    s = CardState(stability=6, difficulty=5, interval_days=6, due_at=NOW + 3 * DAY, reps=2,
                  last_reviewed_at=NOW - 3 * DAY)
    kept = schedule(s, Rating.EASY, NOW, early=True)
    assert (kept.due_at, kept.interval_days, kept.reps, kept.stability) == (s.due_at, 6, 2, 6)
    assert schedule(s, Rating.AGAIN, NOW, early=True).due_at == NOW + RELEARN_SECONDS


def test_rating_comes_from_the_answer_check():
    def result(status):
        return CheckResult(status, "", "")
    assert rating_for(result(Status.CORRECT)) == Rating.GOOD
    assert rating_for(result(Status.ALMOST)) == Rating.HARD
    assert rating_for(result(Status.WRONG)) == Rating.AGAIN


def test_migration_converts_sm2_rows(tmp_path):
    from src.db import connect
    path = tmp_path / "old.sqlite3"
    conn = connect(path)
    conn.execute("ALTER TABLE review_state DROP COLUMN stability")
    conn.execute("ALTER TABLE review_state DROP COLUMN difficulty")
    conn.execute(
        "INSERT INTO units(id, language, level, title, position, retired) VALUES ('u','nl','B1','U',0,0)"
    )
    conn.execute("ALTER TABLE cards DROP COLUMN example_en")
    conn.execute("INSERT INTO cards(id, unit_id, position, english, dutch, type) VALUES ('c','u',0,'e','d','word')")
    conn.execute("INSERT INTO review_state(card_id, direction, ease, interval_days, due_at, reps) "
                 "VALUES ('c','en_nl',1.3,20,1,3)")
    conn.commit()
    conn.close()
    conn = connect(path)
    row = conn.execute("SELECT stability, difficulty FROM review_state").fetchone()
    assert row["stability"] == 20 and 9 < row["difficulty"] <= 10
    assert conn.execute("SELECT example_en FROM cards").fetchone()[0] is None  # column added
