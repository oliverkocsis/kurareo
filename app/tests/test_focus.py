from dataclasses import replace

from src.focus import current_focus
from src.loader import sync_curriculum

from .conftest import make_units, write_dataset


def introduce_all(store, unit_id):
    while (card := store.next_new_card(unit_id)) is not None:
        store.introduce_card(card.id, store.clock(), store.today())


def focus_title(store, **kw):
    unit = current_focus(store, store.today(), **kw)
    return unit.title if unit else None


def test_rotation_moves_on_each_day_and_wraps(store, clock):
    titles = []
    for _ in range(4):
        titles.append(focus_title(store))
        clock.next_day()
    assert titles == ["Unit A", "Unit B", "Unit C", "Unit A"]


def test_same_unit_all_day(store, clock):
    first = focus_title(store)
    clock.advance(3600)
    assert focus_title(store) == first


def test_preview_does_not_commit_the_rotation(store, clock):
    assert focus_title(store, persist=False) == "Unit A"
    clock.next_day()
    assert focus_title(store) == "Unit A"  # nothing was recorded yesterday


def test_units_without_new_cards_are_skipped(store, clock):
    units = {u.title: u for u in store.units_in_order()}
    introduce_all(store, units["Unit B"].id)
    assert focus_title(store) == "Unit A"
    clock.next_day()
    assert focus_title(store) == "Unit C"


def test_exhausted_focus_continues_with_next_unit_same_day(store):
    unit = current_focus(store, store.today())
    introduce_all(store, unit.id)
    assert focus_title(store) == "Unit B"
    assert store.daily(store.today()).focus_unit_id == store.units_in_order()[1].id


def test_focus_differs_from_previous_day_unless_it_is_the_only_option(store, clock):
    units = store.units_in_order()
    introduce_all(store, units[1].id)
    introduce_all(store, units[2].id)
    assert focus_title(store) == "Unit A"
    clock.next_day()
    assert focus_title(store) == "Unit A"  # only unit with cards left


def test_levels_in_curriculum_order_and_active_levels(tmp_path, store, curriculum, clock):
    write_dataset(curriculum, "dutch", "A2", make_units({"Unit X": 1}))
    sync_curriculum(store.conn, curriculum)
    assert [u.title for u in store.units_in_order()][:2] == ["Unit X", "Unit A"]
    assert focus_title(store) == "Unit X"
    clock.next_day()
    store.save_settings(replace(store.settings, active_levels=["nl/B1"]))
    assert focus_title(store) == "Unit A"
