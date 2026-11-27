from dataclasses import replace

from src.scheduler import DAY, Rating
from src.session import ItemKind, Pause, PracticeSession


def configure(store, **kw):
    store.save_settings(replace(store.settings, **kw))


def answer(session, item, rating=Rating.GOOD):
    if item.kind == ItemKind.NEW:
        session.mark_introduced(item)
    else:
        session.rate(item, rating, session.check(item, item.answer))


def test_new_card_shown_first_then_tested_later(store, clock):
    session = PracticeSession(store)
    first = session.next_item()
    assert first.kind == ItemKind.NEW and first.card.english == "en-a1"
    session.mark_introduced(first)
    # not due yet: the next new card comes, the first one is tested later
    second = session.next_item()
    assert second.kind == ItemKind.NEW and second.card.english == "en-a2"
    session.mark_introduced(second)
    clock.advance(65)
    item = session.next_item()
    assert item.kind == ItemKind.REVIEW and item.card.id == first.card.id


def graduate_all_due_yesterday(store, clock):
    with store.conn:
        store.conn.execute(
            "UPDATE review_state SET interval_days=3, reps=2, due_at=? WHERE due_at IS NOT NULL",
            (clock() - DAY,),
        )


def test_mix_serves_up_to_ratio_reviews_after_each_new_card(store, clock):
    configure(store, reviews_per_new=2)
    session = PracticeSession(store)
    for _ in range(4):
        session.mark_introduced(session.next_item())
    graduate_all_due_yesterday(store, clock)  # 8 reviews due (4 cards, 2 directions)
    clock.next_day()
    session = PracticeSession(store)
    kinds = ""
    for _ in range(9):
        item = session.next_item()
        kinds += item.kind.value[0]
        answer(session, item)
    assert kinds == "nrrnrrnrr"


def test_new_cards_are_not_blocked_by_a_backlog(store, clock):
    configure(store, reviews_per_new=1, new_cards_per_day=None)
    session = PracticeSession(store)
    for _ in range(4):
        session.mark_introduced(session.next_item())
    graduate_all_due_yesterday(store, clock)
    session = PracticeSession(store)
    kinds = ""
    for _ in range(6):
        item = session.next_item()
        kinds += item.kind.value[0]
        answer(session, item)
    assert kinds == "nrnrnr"


def test_reviews_continue_when_new_cards_run_out(store, clock):
    configure(store, reviews_per_new=2, new_cards_per_day=0)
    session = PracticeSession(store)
    graduate_all_due_yesterday(store, clock)
    assert session.next_item() is None  # nothing introduced, nothing new allowed
    configure(store, new_cards_per_day=None)
    for _ in range(2):
        session.mark_introduced(session.next_item())
    graduate_all_due_yesterday(store, clock)
    configure(store, new_cards_per_day=0)
    kinds = ""
    for _ in range(4):
        item = session.next_item()
        kinds += item.kind.value[0]
        answer(session, item)
    assert kinds == "rrrr"


def test_daily_new_card_limit(store, clock):
    configure(store, new_cards_per_day=2)
    session = PracticeSession(store)
    for _ in range(2):
        session.mark_introduced(session.next_item())
    item = session.next_item()
    assert item is None or item.kind != ItemKind.NEW
    clock.next_day()
    session = PracticeSession(store)
    assert session.next_item().kind == ItemKind.NEW


def test_limit_off_continues_into_next_unit(store, clock):
    configure(store, new_cards_per_day=None, reviews_per_new=0)
    session = PracticeSession(store)
    titles = []
    for _ in range(5):
        item = session.next_item()
        assert item.kind == ItemKind.NEW
        titles.append(store.unit(item.card.unit_id).title)
        session.mark_introduced(item)
    assert titles == ["Unit A"] * 4 + ["Unit B"]


def test_failed_card_re_enters_the_same_session(store, clock):
    session = PracticeSession(store)
    session.mark_introduced(session.next_item())
    clock.advance(65)
    item = session.next_item()
    assert item.kind == ItemKind.REVIEW
    session.rate(item, Rating.AGAIN)
    clock.advance(65)
    seen = []
    for _ in range(6):
        nxt = session.next_item()
        seen.append((nxt.card.id, nxt.direction))
        answer(session, nxt)
        clock.advance(10)
    assert (item.card.id, item.direction) in seen


def test_offer_extra_when_limit_reached_and_nothing_due(store, clock):
    configure(store, new_cards_per_day=1)
    session = PracticeSession(store)
    session.mark_introduced(session.next_item())
    for _ in range(2):  # both directions, served early as learning cards
        item = session.next_item()
        assert item.kind == ItemKind.REVIEW
        session.rate(item, Rating.GOOD)
    assert session.next_item() is None and session.pause == Pause.OFFER_EXTRA
    session.start_extra_practice()
    extra = session.next_item()
    assert extra.kind == ItemKind.EXTRA
    due_before = extra.state.due_at
    session.rate(extra, Rating.EASY)
    assert store.get_state(extra.card.id, extra.direction).due_at == due_before


def test_nothing_to_do_without_active_levels(store):
    configure(store, active_levels=[])
    session = PracticeSession(store)
    assert session.next_item() is None and session.pause == Pause.DONE


def test_quitting_mid_session_loses_nothing(store, clock):
    session = PracticeSession(store)
    first = session.next_item()
    session.mark_introduced(first)
    clock.advance(130)
    item = session.next_item()
    session.rate(item, Rating.GOOD)
    del session  # quit
    assert store.daily(store.today()).new_cards_added == 1
    assert store.daily(store.today()).cards_reviewed == 1
    resumed = PracticeSession(store)
    opener = resumed.next_item()
    assert opener.kind == ItemKind.NEW  # a session opens with a new card
    resumed.mark_introduced(opener)
    nxt = resumed.next_item()
    # the other direction of the introduced card is still waiting
    assert (nxt.card.id, nxt.kind) == (first.card.id, ItemKind.REVIEW)
    assert nxt.direction != item.direction


def test_due_reviews_are_oldest_and_weakest_first(store, clock):
    session = PracticeSession(store)
    cards = []
    for _ in range(3):
        item = session.next_item()
        session.mark_introduced(item)
        cards.append(item.card.id)
    conn = store.conn
    now = clock()
    with conn:
        conn.execute("UPDATE review_state SET interval_days=5, reps=2, due_at=?, ease=2.5", (now - DAY,))
        conn.execute("UPDATE review_state SET ease=1.5 WHERE card_id=?", (cards[2],))
        conn.execute("UPDATE review_state SET due_at=? WHERE card_id=?", (now - 3 * DAY, cards[1]))
    order = [e.card.id for e in store.due_entries(now)]
    assert order[:2] == [cards[1], cards[1]]
    assert order[2:4] == [cards[2], cards[2]]
