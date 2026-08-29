"""Pick a subset of a sequence — used to choose which uploads get comments fetched.

Each function takes a sequence and returns a list. They work on video IDs or on
raw ``playlistItem`` dicts alike, and compose: ``every_nth(first_n(ids, 20), 2)``.
"""

import random
from collections.abc import Sequence
from typing import TypeVar

T = TypeVar("T")


def first_n(seq: Sequence[T], n: int) -> list[T]:
    """The first ``n`` elements (fewer if the sequence is shorter)."""
    return list(seq[:n])


def every_nth(seq: Sequence[T], n: int, *, start: int = 0) -> list[T]:
    """Every ``n``-th element from ``start`` — ``every_nth(seq, 2)`` is indices 0, 2, 4..."""
    return list(seq[start::n])


def sample(seq: Sequence[T], k: int, *, seed: int | None = None) -> list[T]:
    """``k`` elements chosen at random (all of them if ``k`` exceeds the length).

    Pass ``seed`` for a selection that repeats across runs.
    """
    population = list(seq)
    return random.Random(seed).sample(population, min(k, len(population)))
