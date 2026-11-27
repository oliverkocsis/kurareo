"""The open-ended practice session: builds the queue on the fly.

Mix: after each new card (from today's focus unit) up to ``reviews_per_new`` due
reviews are served. New cards never wait for a backlog, reviews continue when the
new cards run out, and failed cards come back within minutes. Nothing lives only
in memory: every introduction and every rating is written straight away, so a
new session after quitting picks up where the last one stopped.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from .checker import CheckResult, check_answer
from .focus import current_focus
from .scheduler import CardState, Rating, preview, schedule
from .store import Card, DueEntry, Store, Unit


class ItemKind(str, Enum):
    NEW = "new"  # show the answer first; no typing yet
    REVIEW = "review"  # spaced-repetition test
    EXTRA = "extra"  # practice ahead of schedule


class Pause(str, Enum):
    """Why :meth:`PracticeSession.next_item` returned nothing."""
    OFFER_EXTRA = "offer_extra"  # today's work is done; extra practice is possible
    DONE = "done"  # nothing introduced yet and nothing new to learn


@dataclass(frozen=True)
class Item:
    kind: ItemKind
    card: Card
    direction: str = "en_nl"
    state: CardState = CardState()
    started_at: float = 0.0

    @property
    def prompt(self) -> str:
        return self.card.english if self.direction == "en_nl" else self.card.dutch

    @property
    def answer(self) -> str:
        return self.card.dutch if self.direction == "en_nl" else self.card.english

    @property
    def answer_lang(self) -> str:
        return "nl" if self.direction == "en_nl" else "en"

    @property
    def direction_label(self) -> str:
        return "English → Dutch" if self.direction == "en_nl" else "Dutch → English"


class PracticeSession:
    def __init__(self, store: Store, clock: Optional[Callable[[], float]] = None):
        self.store = store
        self.clock = clock or store.clock or time.time
        self.extra_mode = False
        self.pause: Optional[Pause] = None
        # Start with a new card so the focus unit shows up straight away.
        self._reviews_since_new = store.settings.reviews_per_new
        self._last_card_id: Optional[str] = None
        self._extra_seen: set[tuple[str, str]] = set()
        self.reviewed = 0
        self.introduced = 0
        self.focus: Optional[Unit] = current_focus(store, store.today(self.clock()))

    # ------------------------------------------------------------------ queue
    def _pick(self, entries: list[DueEntry], skip: set = frozenset()) -> Optional[DueEntry]:
        """First entry, avoiding the card just shown (its other direction) when possible."""
        usable = [e for e in entries if (e.card.id, e.direction) not in skip]
        for entry in usable:
            if entry.card.id != self._last_card_id:
                return entry
        return usable[0] if usable else None

    def _new_card(self, today: str) -> Optional[Card]:
        limit = self.store.settings.new_cards_per_day
        if limit is not None and self.store.daily(today).new_cards_added >= limit:
            return None
        self.focus = current_focus(self.store, today)
        return self.store.next_new_card(self.focus.id) if self.focus else None

    def new_cards_left_today(self) -> Optional[int]:
        limit = self.store.settings.new_cards_per_day
        if limit is None:
            return None
        return max(0, limit - self.store.daily(self.store.today(self.clock())).new_cards_added)

    def next_item(self) -> Optional[Item]:
        now = self.clock()
        today = self.store.today(now)
        self.pause = None

        due = self._pick(self.store.due_entries(now))
        wants_new = due is None or self._reviews_since_new >= self.store.settings.reviews_per_new
        if wants_new:
            card = self._new_card(today)
            if card is not None:
                return Item(ItemKind.NEW, card, started_at=now)
        if due is not None:
            self._reviews_since_new += 1
            return Item(ItemKind.REVIEW, due.card, due.direction, due.state, now)

        # Nothing due and no new card: learning cards from this session come back early.
        learning = self._pick(self.store.upcoming_learning(now))
        if learning is not None:
            return Item(ItemKind.REVIEW, learning.card, learning.direction, learning.state, now)

        if self.extra_mode:
            entries = self.store.soonest_entries(now)
            extra = self._pick(entries, self._extra_seen)
            if extra is None and entries:  # went through all of them; start another round
                self._extra_seen.clear()
                extra = self._pick(entries)
            if extra is not None:
                return Item(ItemKind.EXTRA, extra.card, extra.direction, extra.state, now)

        self.pause = Pause.OFFER_EXTRA if self.store.has_introduced() else Pause.DONE
        return None

    def start_extra_practice(self) -> None:
        self.extra_mode = True

    # ---------------------------------------------------------------- answers
    def mark_introduced(self, item: Item) -> None:
        """The learner has seen a new card; it is tested later in the session."""
        now = self.clock()
        self.store.introduce_card(item.card.id, now, self.store.today(now))
        self._reviews_since_new = 0
        self._last_card_id = item.card.id
        self.introduced += 1

    def check(self, item: Item, typed: str) -> CheckResult:
        return check_answer(typed, item.answer, item.answer_lang, self.store.settings.strictness)

    def _is_early(self, item: Item, now: float) -> bool:
        return item.kind == ItemKind.EXTRA and (item.state.due_at or 0) > now

    def rating_preview(self, item: Item) -> dict[Rating, str]:
        now = self.clock()
        return preview(item.state, now, early=self._is_early(item, now))

    def rate(self, item: Item, rating: Rating, result: Optional[CheckResult] = None,
             response_ms: Optional[int] = None, active_seconds: int = 0) -> CardState:
        now = self.clock()
        new_state = schedule(item.state, rating, now, early=self._is_early(item, now))
        self.store.record_review(
            item.card.id, item.direction, new_state, rating,
            result.status.value if result else "", response_ms, now, self.store.today(now),
            seconds=active_seconds,
        )
        self._last_card_id = item.card.id
        if item.kind == ItemKind.EXTRA:
            self._extra_seen.add((item.card.id, item.direction))
        self.reviewed += 1
        return new_state

    def add_active_seconds(self, seconds: int) -> None:
        self.store.add_active_seconds(self.store.today(self.clock()), seconds)
