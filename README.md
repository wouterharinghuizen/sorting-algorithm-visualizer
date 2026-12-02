# Sorting algorithm visualizer

[![CI](https://github.com/wouterharinghuizen/sorting-algorithm-visualizer/actions/workflows/ci.yml/badge.svg)](https://github.com/wouterharinghuizen/sorting-algorithm-visualizer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![pygame](https://img.shields.io/badge/pygame-2-green)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Watch **nine sorting algorithms** work step by step, or **race them side by side** on the same list.
Every comparison and write is counted, so you can *see* the difference between O(n²) and O(n log n).

![Quicksort, merge sort, heapsort and bubble sort racing on the same 48 values](docs/race.gif)

## Features

- **9 algorithms:** bubble, cocktail shaker, insertion, selection, Shell (Ciura gaps), merge, quicksort
  (median-of-three), heapsort and LSD radix sort
- **Race mode:** up to 6 algorithms on the same input, with the same number of steps per frame, ranked as they finish
- **4 input patterns:** random, nearly sorted, reversed and few unique. Insertion sort flies on nearly sorted
  data, and quicksort's median-of-three keeps it fast on reversed input
- Live **comparison and write counters**, complexity and stability for every algorithm
- Yellow bars are being **compared**, red bars were just **written**, and green bars mark the finished result
- **Record to GIF** headlessly; that is how the animations on this page were made
- Algorithms are plain Python generators with no pygame dependency, tested on every pattern

![Quicksort on 100 values](docs/quicksort.gif)

## Run it

```console
git clone https://github.com/wouterharinghuizen/sorting-algorithm-visualizer
cd sorting-algorithm-visualizer
pip install -e .
sorting-visualizer                                # quicksort, press SPACE
sorting-visualizer --race quick,merge,heap,bubble
sorting-visualizer -a insertion --pattern "nearly sorted"
```

| Key | Action |
|---|---|
| `SPACE` | start / pause (restarts when finished) |
| `R` | new list |
| `P` | next input pattern |
| `←` `→` | slower / faster (1 to 512 steps per frame) |
| `↑` `↓` | fewer / more values |
| `1`-`9` | pick an algorithm |
| `A` | race quick, merge, heap and Shell sort (press again for one algorithm) |
| `Esc` | quit |

### Make your own GIF

```console
pip install -e ".[gif]"
sorting-visualizer --race shell,insertion --pattern "nearly sorted" -n 80 --speed 8 --record race.gif
```

## How it works

Each algorithm is a generator that sorts the list in place and **yields an event** for every step:

```python
def insertion_sort(a):
    for i in range(1, len(a)):
        j = i
        while j > 0:
            yield COMPARE, j - 1, j
            if a[j - 1] <= a[j]:
                break
            a[j - 1], a[j] = a[j], a[j - 1]
            yield SWAP, j - 1, j
            j -= 1
```

The front end pulls `speed` events per frame, counts them and highlights the indices they mention.
The algorithms don't know anything about drawing, which keeps them short and easy to test.
The tests check every algorithm on every input pattern and on random lists with duplicates. They also check
that the event stream is well formed, and that the O(n²) sorts really do compare more than 3× as often
as the O(n log n) ones.

```console
pip install -e ".[dev]"
pytest
```

## History

This started in January 2022 as a small pygame project with bubble sort and insertion sort.
Version 2 rewrote it with seven more algorithms, race mode, input patterns, GIF recording and tests.

## License

[MIT](LICENSE)
