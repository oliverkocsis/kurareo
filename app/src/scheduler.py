"""FSRS scheduling with four ratings (Again, Hard, Good, Easy).

FSRS (Free Spaced Repetition Scheduler, version 5) models each card with two
numbers: *stability* (days until the chance of recall falls to 90%) and
*difficulty* (1 easy to 10 hard). The chance of recall after ``t`` days is
``R = (1 + FACTOR * t / S) ** DECAY``. The next interval is the time at which
``R`` drops to the desired retention, so a lower target gives longer gaps.

The scheduler is a pure function over :class:`CardState`; the session only calls
:func:`schedule`, and storage keeps the state.

Learning steps: a new card is tested one minute after it was shown, and a
failed card comes back after one minute. The first success after either
graduates the card to a whole-day interval.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Optional

DAY = 86_400.0
RELEARN_SECONDS = 60.0  # a failed card comes back in the same session after a minute
LEARN_SECONDS = 60.0  # a newly introduced card is first tested a minute after it was shown
LEARNED_INTERVAL_DAYS = 21.0  # both directions at or above this interval count as learned
LEECH_LAPSES = 8  # a card forgotten this many times needs a different approach

DEFAULT_RETENTION = 0.9
MIN_RETENTION = 0.7
MAX_RETENTION = 0.97
MAX_INTERVAL_DAYS = 365.0 * 2

# Default FSRS-5 parameters (w0..w18), trained on a large public review dataset.
W = (
    0.40255, 1.18385, 3.173, 15.69105, 7.1949, 0.5345, 1.4604, 0.0046, 1.54575, 0.1192,
    1.01925, 1.9395, 0.11, 0.29605, 2.2698, 0.2315, 2.9898, 0.51655, 0.6621,
)
DECAY = -0.5
FACTOR = 19.0 / 81.0  # chosen so that R(S, S) = 0.9
MIN_STABILITY = 0.01


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4

    @property
    def label(self) -> str:
        return self.name.capitalize()


@dataclass(frozen=True)
class CardState:
    stability: float = 0.0  # days; 0: no memory model yet (new card)
    difficulty: float = 0.0  # 1..10; 0: no memory model yet
    interval_days: float = 0.0  # the interval that was scheduled; < 1 while learning
    due_at: Optional[float] = None  # None: not introduced yet
    reps: int = 0  # consecutive successful reviews since the last failure
    lapses: int = 0  # times forgotten after graduating
    last_reviewed_at: Optional[float] = None

    @property
    def introduced(self) -> bool:
        return self.due_at is not None

    @property
    def learning(self) -> bool:
        """Introduced but not yet graduated to a day interval (new or just failed)."""
        return self.introduced and self.interval_days < 1

    @property
    def leech(self) -> bool:
        return self.lapses >= LEECH_LAPSES


# ---------------------------------------------------------------- FSRS maths
def _clamp_difficulty(d: float) -> float:
    return min(10.0, max(1.0, d))


def retrievability(elapsed_days: float, stability: float) -> float:
    """Chance of recall ``elapsed_days`` after the last review."""
    if stability <= 0:
        return 0.0
    return (1.0 + FACTOR * max(0.0, elapsed_days) / stability) ** DECAY


def next_interval(stability: float, retention: float) -> float:
    """Days until the chance of recall falls to ``retention`` (unrounded)."""
    return stability / FACTOR * (retention ** (1.0 / DECAY) - 1.0)


def _initial_stability(rating: Rating) -> float:
    return max(MIN_STABILITY, W[rating - 1])


def _initial_difficulty(rating: Rating) -> float:
    return _clamp_difficulty(W[4] - math.exp(W[5] * (rating - 1)) + 1.0)


def _next_difficulty(d: float, rating: Rating) -> float:
    delta = -W[6] * (rating - 3)
    damped = d + delta * (10.0 - d) / 9.0  # harder to push a card that is already hard
    reverted = W[7] * _initial_difficulty(Rating.EASY) + (1.0 - W[7]) * damped
    return _clamp_difficulty(reverted)


def _stability_after_recall(d: float, s: float, r: float, rating: Rating) -> float:
    hard_penalty = W[15] if rating == Rating.HARD else 1.0
    easy_bonus = W[16] if rating == Rating.EASY else 1.0
    growth = (
        math.exp(W[8]) * (11.0 - d) * s ** -W[9] * (math.exp(W[10] * (1.0 - r)) - 1.0)
        * hard_penalty * easy_bonus
    )
    return s * (1.0 + growth)


def _stability_after_lapse(d: float, s: float, r: float) -> float:
    new = W[11] * d ** -W[12] * ((s + 1.0) ** W[13] - 1.0) * math.exp(W[14] * (1.0 - r))
    return max(MIN_STABILITY, min(new, s))  # forgetting never raises stability


def _fuzz(interval: float, state: CardState) -> float:
    """Spread long intervals by up to about 5% so cards don't all fall due on one day.

    Deterministic in the card state, so the same answer always gives the same interval.
    """
    if interval < 3:
        return interval
    seed = int(state.stability * 1000) * 31 + state.reps * 17 + state.lapses * 7 + int(interval)
    spread = interval * 0.05
    return interval + ((seed % 1001) / 1000.0 * 2.0 - 1.0) * spread


def _graduate_interval(state: CardState, stability: float, retention: float, rating: Rating) -> float:
    interval = _fuzz(next_interval(stability, retention), replace(state, stability=stability))
    interval = min(MAX_INTERVAL_DAYS, max(1.0, round(interval)))
    if rating == Rating.EASY:
        interval = max(interval, 2.0)  # Easy is never shorter than Good, even at low stability
    return float(interval)


def clamp_retention(retention: float) -> float:
    return min(MAX_RETENTION, max(MIN_RETENTION, float(retention)))


# ------------------------------------------------------------------ scheduling
def introduce(state: CardState, now: float, delay: float = LEARN_SECONDS) -> CardState:
    return replace(state, due_at=now + delay, interval_days=0.0, reps=0)


def schedule(state: CardState, rating: Rating, now: float, *, early: bool = False,
             retention: float = DEFAULT_RETENTION) -> CardState:
    """Return the state after answering with ``rating`` at time ``now``.

    ``early`` marks extra practice on a card that is not due yet: a failure is
    rescheduled as usual, but a success leaves the schedule unchanged so that
    cramming doesn't inflate intervals.
    """
    rating = Rating(rating)
    retention = clamp_retention(retention)
    has_memory = state.stability > 0
    elapsed = 0.0
    if state.last_reviewed_at is not None:
        elapsed = max(0.0, (now - state.last_reviewed_at) / DAY)
    r = retrievability(elapsed, state.stability)
    graduated = state.interval_days >= 1  # a day-interval review, not a learning step

    if rating == Rating.AGAIN:
        if not has_memory:
            stability, difficulty = _initial_stability(rating), _initial_difficulty(rating)
        elif graduated:
            stability = _stability_after_lapse(state.difficulty, state.stability, r)
            difficulty = _next_difficulty(state.difficulty, rating)
        else:  # failing again inside a learning step: the memory is not yet established
            stability = state.stability
            difficulty = _next_difficulty(state.difficulty, rating)
        return CardState(
            stability=stability, difficulty=difficulty, interval_days=0.0,
            due_at=now + RELEARN_SECONDS, reps=0,
            lapses=state.lapses + (1 if graduated else 0), last_reviewed_at=now,
        )
    if early:
        return replace(state, last_reviewed_at=now)

    if not has_memory:  # first success on a new card
        stability, difficulty = _initial_stability(rating), _initial_difficulty(rating)
    elif graduated:
        stability = _stability_after_recall(state.difficulty, state.stability, r, rating)
        difficulty = _next_difficulty(state.difficulty, rating)
    else:  # success after a lapse: the card keeps its reduced stability
        stability = state.stability
        difficulty = _next_difficulty(state.difficulty, rating)
    interval = _graduate_interval(state, stability, retention, rating)
    return CardState(
        stability=round(stability, 4), difficulty=round(difficulty, 4), interval_days=interval,
        due_at=now + interval * DAY, reps=state.reps + 1, lapses=state.lapses, last_reviewed_at=now,
    )
