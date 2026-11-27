"""SM-2 scheduling with four ratings (Again, Hard, Good, Easy).

The scheduler is a pure function over :class:`CardState`, so another algorithm
(FSRS) can replace it later without touching the session or storage code.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Optional

DAY = 86_400.0
MIN_EASE = 1.3
START_EASE = 2.5
RELEARN_SECONDS = 60.0  # a failed card comes back in the same session after a minute
LEARN_SECONDS = 60.0  # a newly introduced card is first tested a minute after it was shown
LEARNED_INTERVAL_DAYS = 21.0  # both directions at or above this interval count as learned


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4

    @property
    def label(self) -> str:
        return self.name.capitalize()


# SM-2 response quality (0..5) for each rating.
_QUALITY = {Rating.AGAIN: 1, Rating.HARD: 3, Rating.GOOD: 4, Rating.EASY: 5}
_FIRST_INTERVAL = {Rating.HARD: 1, Rating.GOOD: 1, Rating.EASY: 4}
_SECOND_INTERVAL = {Rating.HARD: 3, Rating.GOOD: 6, Rating.EASY: 8}
HARD_FACTOR = 1.2
EASY_BONUS = 1.3


@dataclass(frozen=True)
class CardState:
    ease: float = START_EASE
    interval_days: float = 0.0
    due_at: Optional[float] = None  # None: not introduced yet
    reps: int = 0  # consecutive successful reviews
    lapses: int = 0
    last_reviewed_at: Optional[float] = None

    @property
    def introduced(self) -> bool:
        return self.due_at is not None

    @property
    def learning(self) -> bool:
        """Introduced but not yet graduated to a day interval (new or just failed)."""
        return self.introduced and self.interval_days < 1


def introduce(state: CardState, now: float, delay: float = LEARN_SECONDS) -> CardState:
    return replace(state, due_at=now + delay, interval_days=0.0, reps=0)


def schedule(state: CardState, rating: Rating, now: float, *, early: bool = False) -> CardState:
    """Return the state after answering with ``rating`` at time ``now``.

    ``early`` marks extra practice on a card that is not due yet: a failure is
    rescheduled as usual, but a success leaves the schedule unchanged so that
    cramming doesn't inflate intervals.
    """
    rating = Rating(rating)
    if rating == Rating.AGAIN:
        return CardState(
            ease=max(MIN_EASE, state.ease - 0.2),
            interval_days=0.0,
            due_at=now + RELEARN_SECONDS,
            reps=0,
            lapses=state.lapses + (1 if state.reps > 0 or state.interval_days >= 1 else 0),
            last_reviewed_at=now,
        )
    if early:
        return replace(state, last_reviewed_at=now)

    q = _QUALITY[rating]
    ease = max(MIN_EASE, state.ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    if state.reps == 0:
        interval = float(_FIRST_INTERVAL[rating])
    elif state.reps == 1:
        interval = float(_SECOND_INTERVAL[rating])
    else:
        base = max(state.interval_days, 1.0)
        if rating == Rating.HARD:
            interval = base * HARD_FACTOR
        elif rating == Rating.GOOD:
            interval = base * ease
        else:
            interval = base * ease * EASY_BONUS
        interval = max(interval, base + 1)
    interval = float(round(interval))
    return CardState(
        ease=round(ease, 4),
        interval_days=interval,
        due_at=now + interval * DAY,
        reps=state.reps + 1,
        lapses=state.lapses,
        last_reviewed_at=now,
    )


def format_interval(seconds: float) -> str:
    """Short human label for a delay: 1m, 3h, 6d, 2mo, 1.5y."""
    seconds = max(0.0, seconds)
    if seconds < 3600:
        return f"{max(1, round(seconds / 60))}m"
    if seconds < DAY:
        return f"{round(seconds / 3600)}h"
    days = seconds / DAY
    if days < 30:
        return f"{round(days)}d"
    if days < 365:
        return f"{round(days / 30)}mo"
    return f"{days / 365:.1f}y".replace(".0y", "y")


def preview(state: CardState, now: float, *, early: bool = False) -> dict[Rating, str]:
    """Next-interval labels for each rating button."""
    out = {}
    for rating in Rating:
        nxt = schedule(state, rating, now, early=early)
        out[rating] = "–" if nxt.due_at is None else format_interval(nxt.due_at - now)
    return out
