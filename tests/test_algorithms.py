import random

import pytest

from sorting_visualizer.algorithms import ALGORITHMS, COMPARE, SET, SORTED, SWAP
from sorting_visualizer.inputs import PATTERNS


def run(alg, values):
    events = list(alg.fn(values))
    return values, events


@pytest.mark.parametrize("alg", ALGORITHMS, ids=lambda a: a.key)
@pytest.mark.parametrize("pattern", list(PATTERNS), ids=lambda p: p.replace(" ", "-"))
@pytest.mark.parametrize("n", [0, 1, 2, 3, 17, 100])
def test_sorts_every_pattern(alg, pattern, n):
    rng = random.Random(n)
    values = PATTERNS[pattern](n, rng) if n else []
    expected = sorted(values)
    result, _ = run(alg, values)
    assert result == expected


@pytest.mark.parametrize("alg", ALGORITHMS, ids=lambda a: a.key)
def test_random_lists_with_duplicates(alg):
    rng = random.Random(42)
    for _ in range(50):
        values = [rng.randint(0, 30) for _ in range(rng.randint(0, 60))]
        expected = sorted(values)
        assert run(alg, values)[0] == expected


@pytest.mark.parametrize("alg", ALGORITHMS, ids=lambda a: a.key)
def test_events_are_well_formed(alg):
    values = PATTERNS["random"](64, random.Random(1))
    n = len(values)
    _, events = run(alg, values)
    assert events, "every algorithm should report its work"
    for kind, i, j in events:
        assert kind in (COMPARE, SWAP, SET, SORTED)
        assert 0 <= i < n
        if kind in (COMPARE, SWAP):
            assert j is not None and 0 <= j < n
        else:
            assert j is None


def test_radix_sort_makes_no_comparisons():
    radix = next(a for a in ALGORITHMS if a.key == "radix")
    _, events = run(radix, PATTERNS["random"](50, random.Random(3)))
    assert all(kind != COMPARE for kind, _, _ in events)


def test_complexity_shows_in_comparisons():
    """On 200 shuffled values the O(n²) sorts compare far more often than the O(n log n) ones."""
    counts = {}
    for alg in ALGORITHMS:
        values = PATTERNS["random"](200, random.Random(7))
        _, events = run(alg, values)
        counts[alg.key] = sum(1 for e in events if e[0] == COMPARE)
    for slow in ("bubble", "selection", "insertion"):
        for fast in ("merge", "quick", "heap"):
            assert counts[slow] > 3 * counts[fast], (slow, fast, counts)
