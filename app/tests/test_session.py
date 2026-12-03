from dataclasses import replace

from src.scheduler import DAY, Rating
from src.session import BATCH_SIZE, MAX_REVIEWS_BETWEEN_NEW, ItemKind, Pause, PracticeSession, SessionStage


def configure(store, **kw):
    store.save_settings(replace(store.settings, **kw))


def drain_recalls(session):
    """Answer the recalls that follow a new card (word, then example sentence) correctly."""
    count = 0
    while session._pending:
        item = session.next_item()
        assert item.kind in (ItemKind.RECALL, ItemKind.EXAMPLE)
        session.answer(item, session.check(item, item.answer))
        count += 1
    return count


def learn(session):
    """Take the next new card through Learn and its immediate recalls."""
    item = session.next_item()
    assert item.kind == ItemKind.NEW
    session.mark_introduced(item)
    drain_recalls(session)
    return item


def verify_batch(store, session, clock, limit=60):
    """Answer everything right until the current batch is verified."""
    for _ in range(limit):
        done, total = session.batch_progress()
        if total and done == total:
            return
        item = session.next_item()
        if item is None:
            clock.advance(70)
            continue
        if item.kind == ItemKind.NEW:
            session.mark_introduced(item)
            drain_recalls(session)
        elif item.kind == ItemKind.REVIEW:
            session.answer(item, session.check(item, item.answer))
        clock.advance(70)
    raise AssertionError("batch was not verified")


def make_due_yesterday(store, clock):
    with store.conn:
        store.conn.execute(
            "UPDATE review_state SET stability=3, difficulty=5, interval_days=3, reps=2, due_at=? "
            "WHERE due_at IS NOT NULL", (clock() - DAY,),
        )


# ------------------------------------------------------------------ the batch
def test_batch_is_five_new_cards_in_order(store):
    session = PracticeSession(store)
    batch = store.batch()
    assert BATCH_SIZE == 5 and len(batch) == 5
    assert [e.card.english for e in batch] == ["en-a1", "en-a2", "en-a3", "en-a4", "en-b1"]  # next unit takes over
    assert not any(e.introduced for e in batch)
    assert session.batch_progress() == (0, 5)


def test_same_batch_until_every_card_is_verified(store, clock):
    session = PracticeSession(store)
    first_batch = [e.card.id for e in store.batch()]
    for _ in range(5):
        learn(session)
    # all introduced and still in learning: no sixth card, whatever the day
    for _ in range(3):
        clock.next_day()
        resumed = PracticeSession(store)
        assert [e.card.id for e in store.batch()] == first_batch
        item = resumed.next_item()
        assert item is None or item.kind != ItemKind.NEW


def test_next_batch_starts_when_all_cards_are_verified(store, clock):
    session = PracticeSession(store)
    first_batch = {e.card.id for e in store.batch()}
    verify_batch(store, session, clock)
    item = session.next_item()
    new_batch = {e.card.id for e in store.batch()}
    assert not (new_batch & first_batch) and len(new_batch) == 4  # only 4 cards are left
    assert item is not None and item.kind in (ItemKind.NEW, ItemKind.REVIEW)


def test_failed_card_holds_the_batch_back(store, clock):
    session = PracticeSession(store)
    verify_batch(store, session, clock)
    batch = {e.card.id for e in store.batch()}
    # a verified batch moves on at the next request, so fail a card of the next batch instead
    session.next_item()
    session2 = PracticeSession(store)
    for _ in range(4):
        learn(session2)
    clock.advance(70)
    item = session2.next_item()
    assert item.kind == ItemKind.REVIEW
    session2.rate(item, Rating.AGAIN)
    done, total = session2.batch_progress()
    assert done < total
    assert batch.isdisjoint({e.card.id for e in store.batch()})


def test_batch_survives_quitting_and_resumes_unfinished_recalls(store, clock):
    session = PracticeSession(store)
    first = session.next_item()
    session.mark_introduced(first)  # the learner quits before the recalls
    del session
    resumed = PracticeSession(store)
    item = resumed.next_item()
    assert item.kind == ItemKind.RECALL and item.card.id == first.card.id
    resumed.answer(item, resumed.check(item, item.answer))
    item = resumed.next_item()
    assert item.kind == ItemKind.EXAMPLE and item.card.id == first.card.id
    resumed.answer(item, resumed.check(item, item.answer))
    assert resumed.next_item().card.id != first.card.id  # recalls are done and remembered
    assert [e.recalled for e in store.batch()][:2] == [True, False]


def test_inactive_level_batch_is_replaced(store):
    PracticeSession(store)
    configure(store, active_levels=["nl/B2"])
    assert store.batch() == []


# --------------------------------------------------------------------- flow
def test_new_card_is_shown_then_recalled_then_tested_later(store, clock):
    session = PracticeSession(store)
    first = session.next_item()
    assert first.kind == ItemKind.NEW and first.card.english == "en-a1"
    session.mark_introduced(first)
    recall = session.next_item()
    assert (recall.kind, recall.card.id, recall.direction) == (ItemKind.RECALL, first.card.id, "en_nl")
    assert recall.prompt == "en-a1" and recall.answer == "nl-a1"
    session.answer(recall, session.check(recall, recall.answer))
    example = session.next_item()
    assert example.kind == ItemKind.EXAMPLE and example.card.id == first.card.id
    assert example.prompt == "I say en-a1 today."  # the learner translates the English sentence
    assert example.answer == "Ik zeg nl-a1 vandaag."
    session.answer(example, session.check(example, "ik zeg NL-a1 vandaag"))  # case and punctuation ignored
    second = session.next_item()
    assert second.kind == ItemKind.NEW and second.card.english == "en-a2"
    session.mark_introduced(second)
    drain_recalls(session)
    clock.advance(65)
    item = session.next_item()
    assert item.kind == ItemKind.REVIEW and item.card.id == first.card.id


def test_recalls_after_learning_do_not_change_the_schedule(store, clock):
    session = PracticeSession(store)
    first = session.next_item()
    session.mark_introduced(first)
    before = store.get_state(first.card.id, "en_nl")
    drain_recalls(session)
    assert store.get_state(first.card.id, "en_nl") == before
    assert store.daily(store.today()).cards_reviewed == 0


def test_missed_recall_is_asked_once_more_then_moves_on(store, clock):
    session = PracticeSession(store)
    session.mark_introduced(session.next_item())
    recall = session.next_item()
    session.answer(recall, session.check(recall, "wrong"))
    again = session.next_item()
    assert again.kind == ItemKind.RECALL and again.retried and again.card.id == recall.card.id
    session.answer(again, session.check(again, "wrong again"))
    assert session.next_item().kind == ItemKind.EXAMPLE  # no endless loop


def test_missed_sentence_translation_is_not_repeated(store, clock):
    session = PracticeSession(store)
    session.mark_introduced(session.next_item())
    drain = session.next_item()
    session.answer(drain, session.check(drain, drain.answer))
    example = session.next_item()
    session.answer(example, session.check(example, "a different translation"))
    assert session.next_item().kind == ItemKind.NEW


def test_no_translated_example_means_no_sentence_step(store, clock):
    for column in ("example_nl", "example_en"):  # missing either one skips the step
        store.conn.execute("UPDATE cards SET example_nl = 'Ik zeg het.', example_en = 'I say it.'")
        store.conn.execute(f"UPDATE cards SET {column} = NULL")
        store.conn.commit()
        session = PracticeSession(store)
        session.mark_introduced(session.next_item())
        assert session.next_item().kind == ItemKind.RECALL
        assert session.next_item().kind == ItemKind.NEW
        store.conn.execute("UPDATE review_state SET due_at = NULL, interval_days = 0")
        store.clear_batch()
        store.conn.commit()


def test_learning_cards_due_between_new_words_are_interleaved(store, clock):
    session = PracticeSession(store)
    learn(session)
    clock.advance(65)  # the first word is now due for its real test
    assert session.next_item().kind == ItemKind.REVIEW  # served before the second new word


def test_reviews_between_new_words_are_capped(store, clock):
    session = PracticeSession(store)
    for _ in range(2):
        learn(session)
    # a big backlog of older reviews is due; new words still come after a few of them
    make_due_yesterday(store, clock)
    kinds = []
    for _ in range(MAX_REVIEWS_BETWEEN_NEW + 1):
        item = session.next_item()
        kinds.append(item.kind)
        if item.kind == ItemKind.NEW:
            break
        session.answer(item, session.check(item, item.answer))
    assert kinds == [ItemKind.REVIEW] * MAX_REVIEWS_BETWEEN_NEW + [ItemKind.NEW]


def test_failed_card_re_enters_the_same_session(store, clock):
    session = PracticeSession(store)
    learn(session)
    clock.advance(65)
    item = session.next_item()
    assert item.kind == ItemKind.REVIEW
    session.rate(item, Rating.AGAIN)
    clock.advance(65)
    seen = []
    for _ in range(6):
        nxt = session.next_item()
        seen.append((nxt.card.id, nxt.direction))
        if nxt.kind == ItemKind.NEW:
            session.mark_introduced(nxt)
            drain_recalls(session)
        else:
            session.answer(nxt, session.check(nxt, nxt.answer))
        clock.advance(10)
    assert (item.card.id, item.direction) in seen


def test_offer_extra_when_nothing_is_due_and_no_new_cards(store, clock):
    session = PracticeSession(store)
    verify_batch(store, session, clock)
    keep = [e.card.id for e in store.batch()]
    store.conn.execute(f"UPDATE cards SET retired=1 WHERE id NOT IN ({','.join('?' * len(keep))})", keep)
    store.conn.commit()
    session = PracticeSession(store)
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
    first = learn(session)
    clock.advance(130)
    item = session.next_item()
    session.rate(item, Rating.GOOD)
    del session  # quit
    assert store.daily(store.today()).new_cards_added == 1
    assert store.daily(store.today()).cards_reviewed == 1
    resumed = PracticeSession(store)
    nxt = resumed.next_item()
    # the other direction of the learned card is still waiting
    assert (nxt.card.id, nxt.kind) == (first.card.id, ItemKind.REVIEW)
    assert nxt.direction != item.direction


def test_due_reviews_are_oldest_and_weakest_first(store, clock):
    session = PracticeSession(store)
    cards = [learn(session).card.id for _ in range(3)]
    now = clock()
    with store.conn:
        store.conn.execute("UPDATE review_state SET stability=5, difficulty=5, interval_days=5, reps=2, due_at=?",
                           (now - DAY,))
        store.conn.execute("UPDATE review_state SET difficulty=8 WHERE card_id=?", (cards[2],))
        store.conn.execute("UPDATE review_state SET due_at=? WHERE card_id=?", (now - 3 * DAY, cards[1]))
    order = [e.card.id for e in store.due_entries(now)]
    assert order[:2] == [cards[1], cards[1]]
    assert order[2:4] == [cards[2], cards[2]]


# ----------------------------------------------------------------------- time
def test_active_time_is_stored_per_day_and_survives_reopening(store, clock):
    session = PracticeSession(store)
    session.add_active_seconds(125)
    session.add_active_seconds(30)
    clock.next_day()
    PracticeSession(store).add_active_seconds(60)
    reopened = type(store)(store.conn, clock=clock)
    assert reopened.daily(reopened.today(clock() - DAY)).seconds_active == 155
    assert reopened.daily(reopened.today()).seconds_active == 60


# ---------------------------------------------------------- daily content session
def drain_understand(session, store, answer="right"):
    """Run Remember (nothing due) through Understand, answering every exercise card.

    Returns (seen understand items, the first item of the next stage already fetched by
    the transition, since ``next_item`` both advances the stage and returns its first item).
    """
    seen = []
    for _ in range(60):
        item = session.next_item()
        if item is None or item.kind == ItemKind.IMPROVE:
            return seen, item
        if item.kind == ItemKind.READING:
            session.mark_read(item)
        elif item.kind == ItemKind.UNDERSTAND:
            seen.append(item)
            typed = item.answer if answer == "right" else "totally wrong answer"
            session.answer(item, session.check(item, typed))
        else:
            raise AssertionError(f"unexpected item kind in Remember/Understand: {item.kind}")
    raise AssertionError("Understand did not finish")


def test_daily_unit_runs_remember_then_understand_then_improve(daily_store, clock):
    session = PracticeSession(daily_store)
    assert session.stage == SessionStage.REMEMBER
    # nothing is due yet on a brand new daily unit: Remember is skipped straight away
    first = session.next_item()
    assert session.stage == SessionStage.UNDERSTAND
    assert first.kind == ItemKind.READING

    session.mark_read(first)
    kinds_and_types = []
    while session.stage == SessionStage.UNDERSTAND:
        item = session.next_item()
        if item is None:
            break
        kinds_and_types.append(item.card.type)
        session.answer(item, session.check(item, item.answer))
    assert sorted(kinds_and_types) == ["cloze", "comprehension", "vocab"]
    # everything was answered correctly: Improve has nothing to surface and is skipped
    assert session.stage is None
    assert daily_store.daily(daily_store.today()).stage is None


def test_remember_serves_due_reviews_before_understand_starts(daily_store, clock):
    session = PracticeSession(daily_store)
    # Simulate an earlier review of this unit's card that is now due again (one direction only).
    card = daily_store.cards_in_order(session.focus.id)[0]
    daily_store.introduce_card(card.id, clock(), daily_store.today())
    with daily_store.conn:
        daily_store.conn.execute(
            "UPDATE review_state SET stability=3, difficulty=5, interval_days=3, reps=2, due_at=? "
            "WHERE card_id=? AND direction='en_nl'",
            (clock() - DAY, card.id),
        )
        daily_store.conn.execute("UPDATE review_state SET due_at=NULL WHERE card_id=? AND direction='nl_en'",
                                 (card.id,))
    session = PracticeSession(daily_store)
    assert session.stage == SessionStage.REMEMBER
    item = session.next_item()
    assert item.kind == ItemKind.REVIEW and item.card.id == card.id
    session.rate(item, Rating.GOOD)
    nxt = session.next_item()
    assert session.stage == SessionStage.UNDERSTAND
    assert nxt.kind == ItemKind.READING


def test_understand_card_is_scheduled_through_fsrs_like_any_other_card(daily_store, clock):
    session = PracticeSession(daily_store)
    reading = session.next_item()
    session.mark_read(reading)
    item = session.next_item()
    assert item.kind == ItemKind.UNDERSTAND
    before = daily_store.get_state(item.card.id, "en_nl")
    assert not before.introduced
    session.answer(item, session.check(item, item.answer))
    after = daily_store.get_state(item.card.id, "en_nl")
    assert after.introduced and after.interval_days >= 1  # graduated on a correct first answer
    assert daily_store.daily(daily_store.today()).new_cards_added == 1


def test_improve_surfaces_only_missed_understand_items_without_double_scheduling(daily_store, clock):
    session = PracticeSession(daily_store)
    missed, item = drain_understand(session, daily_store, answer="wrong")
    assert session.stage == SessionStage.IMPROVE
    improve_items = []
    while item is not None and item.kind == ItemKind.IMPROVE:
        improve_items.append(item)
        before = daily_store.get_state(item.card.id, "en_nl")
        session.answer(item, session.check(item, item.answer))
        after = daily_store.get_state(item.card.id, "en_nl")
        assert after == before  # a correction doesn't change the schedule a second time
        item = session.next_item()
    assert {i.card.id for i in improve_items} == {i.card.id for i in missed}


def test_non_daily_unit_keeps_the_generic_batch_flow(store, clock):
    session = PracticeSession(store)
    assert session.stage is None
    item = session.next_item()
    assert item.kind == ItemKind.NEW
