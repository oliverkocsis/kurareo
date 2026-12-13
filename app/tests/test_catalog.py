from src.catalog import build_catalog
from src.db import connect
from src.session import ItemKind, PracticeSession
from src.store import Store


def snapshot(conn, table):
    return [tuple(row) for row in conn.execute(f"SELECT * FROM {table}")]


def test_catalog_hide_only_affects_continuing_and_sorts_due(store, clock):
    a, b, c = store.units_in_order()
    assert not build_catalog(store, clock()).continuing
    assert not build_catalog(store, clock()).recommended
    # Deliberately older due dates in the second unit, as in a v3 learner DB.
    for unit, elapsed in [(a, 500), (b, 900)]:
        card = store.next_new_card(unit.id)
        store.introduce_card(card.id, clock() - elapsed, store.today())
    before = [snapshot(store.conn, t) for t in ("review_state", "batch_cards", "review_log")]
    assert [card.unit for card in build_catalog(store, clock()).recommended] == [b, a]
    store.hide_unit(b.id)
    catalog = build_catalog(store, clock())
    assert [card.unit for card in catalog.continuing] == [a]
    assert [card.unit for card in catalog.recommended] == [b, a]
    assert {card.unit for shelf in catalog.themed.values() for card in shelf} == {a, b, c}
    assert [snapshot(store.conn, t) for t in ("review_state", "batch_cards", "review_log")] == before


def test_switch_and_restart_resume_exact_prompt_and_recall_retry(store, tmp_path, clock):
    a, b, _ = store.units_in_order()
    session = PracticeSession(store, unit=a)
    first = session.next_item()
    session.mark_introduced(first)
    recall = session.next_item()
    session.answer(recall, session.check(recall, "not Dutch"))
    retry = session.next_item()
    assert retry.retried

    other = PracticeSession(store, unit=b)
    other_card = other.next_item()
    assert other_card.card.unit_id == b.id
    other.mark_introduced(other_card)
    state_before = snapshot(store.conn, "review_state")
    store.hide_unit(a.id)
    with connect(tmp_path / "test.sqlite3") as conn:
        restarted = Store(conn, clock=clock)
        session = PracticeSession(restarted, unit=a)
        recalled = session.next_item()
        assert (recalled.kind, recalled.card, recalled.retried) == (ItemKind.RECALL, first.card, True)
        session.answer(recalled, session.check(recalled, recalled.answer))
        sentence = PracticeSession(restarted, unit=a).next_item()
        assert (sentence.kind, sentence.card) == (ItemKind.EXAMPLE, first.card)
        assert restarted.resume_point(b.id).card_id == other_card.card.id
        assert snapshot(conn, "review_state") == state_before
        assert a not in [card.unit for card in build_catalog(restarted, clock()).continuing]
        assert not conn.execute("SELECT * FROM review_log").fetchall()


def test_opening_review_before_restart_does_not_replace_it_with_newer_due_card(store, clock):
    a, _, _ = store.units_in_order()
    session = PracticeSession(store, unit=a)
    item = session.next_item()
    session.mark_introduced(item)
    for _ in range(2):
        recall = session.next_item()
        session.answer(recall, session.check(recall, recall.answer))
    clock.advance(180)
    pending = session.next_item()
    assert pending.kind == ItemKind.REVIEW
    clock.next_day()
    exact = PracticeSession(store, unit=a).next_item()
    assert (exact.card, exact.direction, exact.kind) == (pending.card, pending.direction, pending.kind)
