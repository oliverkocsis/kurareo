"""The home catalog's themed shelves, independent of the practice queue."""

from dataclasses import dataclass

from .store import Store, Unit, UnitProgress

THEMES = ("Everyday Life & Family", "Work & Professional Dutch", "Media, Society & Culture")

_BUILTIN_THEMES = {
    "Work and career": THEMES[1],
    "Education": THEMES[1],
    "Phone calls and complaints": THEMES[1],
    "Media and technology": THEMES[2],
    "Society and administration": THEMES[2],
    "Environment and travel": THEMES[2],
    "Opinions and discussion": THEMES[2],
}


def unit_theme(unit: Unit) -> str:
    return _BUILTIN_THEMES.get(unit.title, THEMES[0])


@dataclass(frozen=True)
class CatalogCard:
    progress: UnitProgress
    due: int
    oldest_due: float | None = None
    last_active: float | None = None
    hidden: bool = False
    started: bool = False

    @property
    def unit(self) -> Unit:
        return self.progress.unit


@dataclass(frozen=True)
class Catalog:
    continuing: list[CatalogCard]
    recommended: list[CatalogCard]
    themed: dict[str, list[CatalogCard]]
    hidden_count: int


def build_catalog(store: Store, now: float) -> Catalog:
    activity = {r["unit_id"]: r for r in store.conn.execute(
        "SELECT unit_id, last_opened, hidden, card_id FROM unit_navigation"
    )}
    reviews = {r["unit_id"]: r for r in store.conn.execute(
        "SELECT c.unit_id, COUNT(CASE WHEN rs.due_at <= ? THEN 1 END) AS due, "
        "MIN(CASE WHEN rs.due_at <= ? THEN rs.due_at END) AS oldest, "
        "MAX(rs.last_reviewed_at) AS last_review "
        "FROM review_state rs JOIN cards c ON c.id = rs.card_id WHERE c.retired = 0 GROUP BY c.unit_id",
        (now, now),
    )}
    continuing, recommended = [], []
    themed: dict[str, list[CatalogCard]] = {theme: [] for theme in THEMES}
    hidden_count = 0
    active_levels = set(store.active_level_keys())
    for progress in store.unit_progress():
        if not progress.total:
            continue
        unit = progress.unit
        nav = activity.get(unit.id)
        review = reviews.get(unit.id)
        last_active = nav["last_opened"] if nav and nav["last_opened"] is not None else (
            review["last_review"] if review else None
        )
        started = bool(progress.introduced or last_active is not None)
        due, oldest = (review["due"], review["oldest"]) if review else (0, None)
        hidden = bool(nav and nav["hidden"])
        card = CatalogCard(progress, due, oldest, last_active, hidden, started)
        if started and (progress.learned < progress.total or (nav and nav["card_id"])):
            if hidden:
                hidden_count += 1
            else:
                continuing.append(card)
        if oldest is not None and unit.level_key in active_levels:
            recommended.append(card)
        themed[unit_theme(unit)].append(card)
    continuing.sort(key=lambda c: -(c.last_active or 0))
    recommended.sort(key=lambda c: c.oldest_due)
    return Catalog(continuing, recommended, themed, hidden_count)
