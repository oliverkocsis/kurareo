"""The open-ended practice session: builds the queue on the fly.

New words come in a fixed batch of five that stays the same until every word in it is
verified (answered right in both directions). Each new word is shown (Learn) and then
recalled straight away, the word and then its example sentence, before the next one. Due
reviews are served between new words, a few at a time, so a backlog never blocks new
words and new words never starve the reviews. Nothing lives only in memory except the
short queue of recalls after a word: every introduction, rating and batch change is
written straight away, so a new session picks up exactly where the last one stopped.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from enum import Enum
from typing import Callable, Optional

from .checker import CheckResult, Status, check_answer, check_sentence
from .focus import current_focus
from .scheduler import CardState, Rating, schedule
from .store import BatchEntry, Card, DueEntry, Store, Unit

BATCH_SIZE = 5
MAX_REVIEWS_BETWEEN_NEW = 4  # due reviews served between two new words (fewer when fewer are due)
STRICTNESS = "normal"  # typing strictness is not a setting

# The learner never grades themselves: the rating comes from the checked answer.
RATING_FOR_STATUS = {Status.CORRECT: Rating.GOOD, Status.ALMOST: Rating.HARD, Status.WRONG: Rating.AGAIN}


def rating_for(result: CheckResult) -> Rating:
    return RATING_FOR_STATUS[result.status]


class ItemKind(str, Enum):
    NEW = "new"  # learn: show the answer first; no typing yet
    RECALL = "recall"  # recall the word right after learning it (not scheduled)
    EXAMPLE = "example"  # translate the whole example sentence into Dutch (not scheduled)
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
    retried: bool = False  # a recall that is asked a second time after a miss

    @property
    def scheduled(self) -> bool:
        """Whether the answer changes the card's schedule."""
        return self.kind in (ItemKind.REVIEW, ItemKind.EXTRA)

    @property
    def prompt(self) -> str:
        if self.kind == ItemKind.EXAMPLE:
            return self.card.example_en or ""
        return self.card.english if self.direction == "en_nl" else self.card.dutch

    @property
    def answer(self) -> str:
        if self.kind == ItemKind.EXAMPLE:
            return self.card.example_nl or ""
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
        self._reviews_since_new = 0
        self._last_card_id: Optional[str] = None
        self._extra_seen: set[tuple[str, str]] = set()
        self._pending: list[Item] = []  # recalls that follow a newly learned card, in order
        self.reviewed = 0
        self.introduced = 0
        self.focus: Optional[Unit] = None
        self._resume()

    # ------------------------------------------------------------------ queue
    def _pick(self, entries: list[DueEntry], skip: set = frozenset()) -> Optional[DueEntry]:
        """First entry, avoiding the card just shown (its other direction) when possible."""
        usable = [e for e in entries if (e.card.id, e.direction) not in skip]
        for entry in usable:
            if entry.card.id != self._last_card_id:
                return entry
        return usable[0] if usable else None

    def _ensure_batch(self, today: str) -> list[BatchEntry]:
        """The current batch, or the next one when the last is verified (or none exists yet)."""
        batch = self.store.batch()
        if batch and not all(e.verified for e in batch):
            return batch
        self.store.clear_batch()
        for _ in range(BATCH_SIZE):
            self.focus = current_focus(self.store, today)
            card = self.store.next_new_card(self.focus.id) if self.focus else None
            if card is None:
                break
            self.store.add_to_batch(card.id)
        return self.store.batch()

    def _recalls_for(self, card: Card) -> list[Item]:
        items = [Item(ItemKind.RECALL, card, "en_nl")]
        if card.example_nl and card.example_en:  # translate the English sentence into Dutch
            items.append(Item(ItemKind.EXAMPLE, card, "en_nl"))
        return items

    def _resume(self) -> None:
        """Pick up where the learner left off: unfinished recalls after a word they just learned."""
        today = self.store.today(self.clock())
        self.focus = current_focus(self.store, today)
        for entry in self._ensure_batch(today):
            if entry.introduced and not entry.recalled:
                self._pending.extend(self._recalls_for(entry.card))

    def batch_progress(self) -> tuple[int, int]:
        """(words in the current batch that are verified, words in the batch)."""
        batch = self.store.batch()
        return sum(e.verified for e in batch), len(batch)

    def next_item(self) -> Optional[Item]:
        now = self.clock()
        today = self.store.today(now)
        self.pause = None
        if self._pending:
            return replace(self._pending.pop(0), started_at=now)

        batch = self._ensure_batch(today)
        waiting = next((e.card for e in batch if not e.introduced), None)
        due = self._pick(self.store.due_entries(now))
        if waiting is not None and (due is None or self._reviews_since_new >= MAX_REVIEWS_BETWEEN_NEW):
            return Item(ItemKind.NEW, waiting, started_at=now)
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
        # Recall the word straight away, then the example sentence, before the next new card.
        self._pending = self._recalls_for(item.card)

    def check(self, item: Item, typed: str) -> CheckResult:
        if item.kind == ItemKind.EXAMPLE:
            return check_sentence(typed, item.answer)
        return check_answer(typed, item.answer, item.answer_lang, STRICTNESS)

    def _is_early(self, item: Item, now: float) -> bool:
        return item.kind == ItemKind.EXTRA and (item.state.due_at or 0) > now

    def _schedule(self, item: Item, rating: Rating, now: float) -> CardState:
        return schedule(item.state, rating, now, early=self._is_early(item, now))

    def is_leech(self, item: Item, result: CheckResult) -> bool:
        return item.scheduled and self._schedule(item, rating_for(result), self.clock()).leech

    def answer(self, item: Item, result: CheckResult, response_ms: Optional[int] = None,
               active_seconds: int = 0) -> Optional[CardState]:
        """Save the answer; the rating is worked out from the check result.

        Recalls right after learning (word and example sentence) are practice only: they
        don't change the schedule, and a missed word is asked once more straight away
        (a missed sentence is not: other translations can be right too). The card is
        tested for real a minute later, between the next new words.
        """
        if not item.scheduled:
            if result.status == Status.WRONG and not item.retried and item.kind == ItemKind.RECALL:
                self._pending.insert(0, replace(item, retried=True))
            if not any(p.card.id == item.card.id for p in self._pending):
                self.store.mark_recalled(item.card.id)  # all recalls of this word are done
            return None
        return self.rate(item, rating_for(result), result, response_ms, active_seconds)

    def rate(self, item: Item, rating: Rating, result: Optional[CheckResult] = None,
             response_ms: Optional[int] = None, active_seconds: int = 0) -> CardState:
        now = self.clock()
        new_state = self._schedule(item, rating, now)
        recorded = self.store.record_review(
            item.card.id, item.direction, new_state, rating,
            result.status.value if result else "", response_ms, now, self.store.today(now),
            seconds=active_seconds, expected=item.state if item.scheduled else None,
        )
        self._last_card_id = item.card.id
        if item.kind == ItemKind.EXTRA:
            self._extra_seen.add((item.card.id, item.direction))
        if recorded:
            self.reviewed += 1
            return new_state
        return self.store.get_state(item.card.id, item.direction)

    def add_active_seconds(self, seconds: int) -> None:
        self.store.add_active_seconds(self.store.today(self.clock()), seconds)
