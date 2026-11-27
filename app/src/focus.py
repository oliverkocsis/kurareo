"""Daily focus unit: the one unit that today's new cards come from.

Units rotate in curriculum order (level, then unit position) and wrap around.
Today's unit differs from the previous day's, units with nothing left to
introduce are skipped, and when today's unit runs out the next one takes over.
"""

from __future__ import annotations

from typing import Optional

from .store import Store, Unit


def _rotate(units: list[Unit], after: Optional[str], has_new, avoid: Optional[str]) -> Optional[Unit]:
    if not units:
        return None
    ids = [u.id for u in units]
    start = ids.index(after) + 1 if after in ids else 0
    ordered = units[start:] + units[:start]
    fallback = None
    for unit in ordered:
        if not has_new(unit):
            continue
        if unit.id == avoid:
            fallback = unit  # only if nothing else has new cards
            continue
        return unit
    return fallback


def current_focus(store: Store, today: str, *, persist: bool = True) -> Optional[Unit]:
    """Today's focus unit, picking or advancing it when needed.

    With ``persist=False`` nothing is written, so the Home screen can preview the
    unit without committing the rotation on a day the learner doesn't practise.
    """
    units = store.units_in_order()  # every unit, so the rotation keeps its place
    active = set(store.active_level_keys())
    remaining = store.unintroduced_counts()

    def has_new(unit: Unit) -> bool:
        return unit.level_key in active and remaining.get(unit.id, 0) > 0

    daily = store.daily(today)
    if daily.focus_unit_id:
        current = store.unit(daily.focus_unit_id)
        if current and has_new(current):
            return current
        pick = _rotate(units, daily.focus_unit_id, has_new, avoid=None)
    else:
        previous = store.last_focus_before(today)
        pick = _rotate(units, previous, has_new, avoid=previous)
    if persist and pick is not None and pick.id != daily.focus_unit_id:
        store.set_focus(today, pick.id)
    return pick
