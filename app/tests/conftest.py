from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.db import connect
from src.loader import sync_curriculum
from src.store import Store

# Fixed local noon so "today" never crosses midnight by accident during a test.
START = 1_800_014_400.0


def make_units(spec: dict[str, int]) -> list[dict]:
    """{"Unit A": 3} -> units with cards a1..a3 (english eN, dutch dN)."""
    units = []
    for title, count in spec.items():
        tag = title.split()[-1].lower()
        units.append({
            "title": title,
            "cards": [
                {"english": f"en-{tag}{i}", "dutch": f"nl-{tag}{i}", "type": "word",
                 "example_nl": f"Ik zeg nl-{tag}{i} vandaag.",
                 "example_en": f"I say en-{tag}{i} today."}
                for i in range(1, count + 1)
            ],
        })
    return units


def write_dataset(root: Path, language_dir: str, level: str, units: list[dict], language: str = "nl") -> Path:
    path = root / language_dir / level.lower() / "dataset.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"level": level, "language": language, "units": units},
                                   allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


class Clock:
    def __init__(self, start: float = START):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def next_day(self, days: int = 1) -> None:
        self.now += days * 86_400


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def curriculum(tmp_path: Path) -> Path:
    root = tmp_path / "curriculum"
    write_dataset(root, "dutch", "B1", make_units({"Unit A": 4, "Unit B": 3, "Unit C": 2}))
    return root


@pytest.fixture
def store(tmp_path: Path, curriculum: Path, clock: Clock) -> Store:
    conn = connect(tmp_path / "test.sqlite3")
    sync_curriculum(conn, curriculum)
    yield Store(conn, clock=clock)
    conn.close()
