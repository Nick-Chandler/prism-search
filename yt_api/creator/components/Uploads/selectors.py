"""Pick a subset of a sequence — used to choose which uploads get comments fetched.

Each function takes a sequence and returns a list. They work on video IDs or on
raw ``playlistItem`` dicts alike, and compose: ``every_nth(first_n(ids, 20), 2)``.
"""

import random
from collections.abc import Callable, Sequence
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


def select(
    *,
    first: int | None = None,
    every: int | None = None,
    sample_k: int | None = None,
    seed: int | None = None,
) -> Callable[[Sequence[T]], list[T]]:
    """Build a one-arg selector from the primitives above — no ``lambda`` / ``partial``.

    Returns a ``sequence -> list`` function, which is exactly what
    ``Creator(comment_selector=...)`` wants. The steps run in order:
    ``first_n`` (if ``first``), then ``every_nth`` (if ``every``), then
    ``sample`` (if ``sample_k``); any left as ``None`` is skipped.

        select(first=20)              # the 20 most recent
        select(first=20, every=2)     # every 2nd of the first 20 -> 10
        select(sample_k=5, seed=0)    # 5 at random, repeatable
    """

    def selector(seq: Sequence[T]) -> list[T]:
        result = list(seq)
        if first is not None:
            result = first_n(result, first)
        if every is not None:
            result = every_nth(result, every)
        if sample_k is not None:
            result = sample(result, sample_k, seed=seed)
        return result

    return selector
