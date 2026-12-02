"""Sorting algorithms as generators.

Every algorithm sorts a list in place and yields an event for each step the visualizer
should draw:

* ``(COMPARE, i, j)``: ``a[i]`` and ``a[j]`` are being compared
* ``(SWAP, i, j)``:    ``a[i]`` and ``a[j]`` were just swapped
* ``(SET, i, None)``:  ``a[i]`` was just overwritten (merge sort, radix sort)
* ``(SORTED, i, None)``: ``a[i]`` is in its final position

The module has no dependencies, so it can be tested without pygame.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterator, List, Optional, Tuple

COMPARE = "compare"
SWAP = "swap"
SET = "set"
SORTED = "sorted"

Event = Tuple[str, int, Optional[int]]
SortFn = Callable[[List[int]], Iterator[Event]]


def bubble_sort(a: List[int]) -> Iterator[Event]:
    """Repeatedly swap neighbours; the largest value bubbles to the end each pass."""
    n = len(a)
    for end in range(n - 1, 0, -1):
        swapped = False
        for j in range(end):
            yield COMPARE, j, j + 1
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
                yield SWAP, j, j + 1
        yield SORTED, end, None
        if not swapped:
            break


def cocktail_shaker_sort(a: List[int]) -> Iterator[Event]:
    """Bubble sort in both directions, which moves small values ("turtles") faster."""
    lo, hi = 0, len(a) - 1
    while lo < hi:
        swapped = False
        for j in range(lo, hi):
            yield COMPARE, j, j + 1
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
                yield SWAP, j, j + 1
        yield SORTED, hi, None
        hi -= 1
        if not swapped:
            break
        swapped = False
        for j in range(hi, lo, -1):
            yield COMPARE, j - 1, j
            if a[j - 1] > a[j]:
                a[j - 1], a[j] = a[j], a[j - 1]
                swapped = True
                yield SWAP, j - 1, j
        yield SORTED, lo, None
        lo += 1
        if not swapped:
            break


def insertion_sort(a: List[int]) -> Iterator[Event]:
    """Grow a sorted prefix by inserting each next value into place."""
    for i in range(1, len(a)):
        j = i
        while j > 0:
            yield COMPARE, j - 1, j
            if a[j - 1] <= a[j]:
                break
            a[j - 1], a[j] = a[j], a[j - 1]
            yield SWAP, j - 1, j
            j -= 1


def selection_sort(a: List[int]) -> Iterator[Event]:
    """Find the minimum of the unsorted part and put it in front."""
    n = len(a)
    for i in range(n - 1):
        smallest = i
        for j in range(i + 1, n):
            yield COMPARE, smallest, j
            if a[j] < a[smallest]:
                smallest = j
        if smallest != i:
            a[i], a[smallest] = a[smallest], a[i]
            yield SWAP, i, smallest
        yield SORTED, i, None


def shell_sort(a: List[int]) -> Iterator[Event]:
    """Insertion sort over shrinking gaps (Ciura's gap sequence)."""
    gaps = [701, 301, 132, 57, 23, 10, 4, 1]
    n = len(a)
    for gap in gaps:
        if gap >= n:
            continue
        for i in range(gap, n):
            j = i
            while j >= gap:
                yield COMPARE, j - gap, j
                if a[j - gap] <= a[j]:
                    break
                a[j - gap], a[j] = a[j], a[j - gap]
                yield SWAP, j - gap, j
                j -= gap


def merge_sort(a: List[int]) -> Iterator[Event]:
    """Split in halves, sort each, merge them back (stable, O(n log n))."""

    def sort(lo: int, hi: int) -> Iterator[Event]:
        if hi - lo < 2:
            return
        mid = (lo + hi) // 2
        yield from sort(lo, mid)
        yield from sort(mid, hi)
        left, right = a[lo:mid], a[mid:hi]
        i = j = 0
        k = lo
        while i < len(left) and j < len(right):
            yield COMPARE, lo + i, mid + j
            if left[i] <= right[j]:
                a[k] = left[i]
                i += 1
            else:
                a[k] = right[j]
                j += 1
            yield SET, k, None
            k += 1
        for value in left[i:] + right[j:]:
            a[k] = value
            yield SET, k, None
            k += 1

    yield from sort(0, len(a))


def quick_sort(a: List[int]) -> Iterator[Event]:
    """Partition around a median-of-three pivot (Lomuto scheme), then recurse."""

    def sort(lo: int, hi: int) -> Iterator[Event]:
        while lo < hi:
            mid = (lo + hi) // 2
            # Median of three, moved to `hi` as the pivot.
            for x, y in ((lo, mid), (mid, hi), (lo, mid)):
                yield COMPARE, x, y
                if a[x] > a[y]:
                    a[x], a[y] = a[y], a[x]
                    yield SWAP, x, y
            a[mid], a[hi] = a[hi], a[mid]
            yield SWAP, mid, hi
            pivot = a[hi]
            store = lo
            for i in range(lo, hi):
                yield COMPARE, i, hi
                if a[i] < pivot:
                    if i != store:
                        a[i], a[store] = a[store], a[i]
                        yield SWAP, i, store
                    store += 1
            a[store], a[hi] = a[hi], a[store]
            yield SWAP, store, hi
            yield SORTED, store, None
            # Recurse into the smaller side, loop on the larger: O(log n) stack depth.
            if store - lo < hi - store:
                yield from sort(lo, store - 1)
                lo = store + 1
            else:
                yield from sort(store + 1, hi)
                hi = store - 1

    yield from sort(0, len(a) - 1)


def heap_sort(a: List[int]) -> Iterator[Event]:
    """Build a max-heap, then repeatedly move the maximum to the end."""
    n = len(a)

    def sift_down(root: int, end: int) -> Iterator[Event]:
        while 2 * root + 1 < end:
            child = 2 * root + 1
            if child + 1 < end:
                yield COMPARE, child, child + 1
                if a[child] < a[child + 1]:
                    child += 1
            yield COMPARE, root, child
            if a[root] >= a[child]:
                return
            a[root], a[child] = a[child], a[root]
            yield SWAP, root, child
            root = child

    for start in range(n // 2 - 1, -1, -1):
        yield from sift_down(start, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        yield SWAP, 0, end
        yield SORTED, end, None
        yield from sift_down(0, end)


def radix_sort(a: List[int]) -> Iterator[Event]:
    """LSD radix sort, base 10: no comparisons at all, one stable pass per digit."""
    if not a:
        return
    if min(a) < 0:
        raise ValueError("radix sort here only handles non-negative integers")
    exp = 1
    while max(a) // exp > 0:
        buckets: List[List[int]] = [[] for _ in range(10)]
        for value in a:
            buckets[(value // exp) % 10].append(value)
        k = 0
        for bucket in buckets:
            for value in bucket:
                a[k] = value
                yield SET, k, None
                k += 1
        exp *= 10


@dataclass(frozen=True)
class Algorithm:
    """An algorithm and the facts shown next to it."""

    key: str
    name: str
    fn: SortFn
    average: str
    worst: str
    stable: bool


ALGORITHMS: List[Algorithm] = [
    Algorithm("bubble", "Bubble sort", bubble_sort, "O(n²)", "O(n²)", True),
    Algorithm("cocktail", "Cocktail shaker sort", cocktail_shaker_sort, "O(n²)", "O(n²)", True),
    Algorithm("insertion", "Insertion sort", insertion_sort, "O(n²)", "O(n²)", True),
    Algorithm("selection", "Selection sort", selection_sort, "O(n²)", "O(n²)", False),
    Algorithm("shell", "Shell sort", shell_sort, "~O(n^1.3)", "O(n²)", False),
    Algorithm("merge", "Merge sort", merge_sort, "O(n log n)", "O(n log n)", True),
    Algorithm("quick", "Quicksort", quick_sort, "O(n log n)", "O(n²)", False),
    Algorithm("heap", "Heapsort", heap_sort, "O(n log n)", "O(n log n)", False),
    Algorithm("radix", "Radix sort (LSD)", radix_sort, "O(n·k)", "O(n·k)", True),
]

BY_KEY = {alg.key: alg for alg in ALGORITHMS}
