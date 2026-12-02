"""Input patterns: the same algorithm can look very different on different data."""

from __future__ import annotations

import random
from typing import Callable, Dict, List


def shuffled(n: int, rng: random.Random) -> List[int]:
    values = list(range(1, n + 1))
    rng.shuffle(values)
    return values


def nearly_sorted(n: int, rng: random.Random) -> List[int]:
    values = list(range(1, n + 1))
    for _ in range(max(1, n // 20)):
        i, j = rng.randrange(n), rng.randrange(n)
        values[i], values[j] = values[j], values[i]
    return values


def reversed_order(n: int, rng: random.Random) -> List[int]:
    return list(range(n, 0, -1))


def few_unique(n: int, rng: random.Random) -> List[int]:
    levels = [n // 5, 2 * n // 5, 3 * n // 5, 4 * n // 5, n]
    return [rng.choice(levels) for _ in range(n)]


PATTERNS: Dict[str, Callable[[int, random.Random], List[int]]] = {
    "random": shuffled,
    "nearly sorted": nearly_sorted,
    "reversed": reversed_order,
    "few unique": few_unique,
}
