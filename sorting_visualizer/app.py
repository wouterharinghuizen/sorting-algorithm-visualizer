"""The pygame front end: one algorithm full screen, or several racing side by side."""

from __future__ import annotations

import argparse
import colorsys
import math
import os
import random
import sys
import time
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

import pygame

from .algorithms import ALGORITHMS, BY_KEY, COMPARE, SET, SORTED, SWAP, Algorithm, Event
from .inputs import PATTERNS

Color = Tuple[int, int, int]

BACKGROUND: Color = (15, 17, 26)
PANEL: Color = (24, 27, 40)
TEXT: Color = (230, 232, 240)
MUTED: Color = (136, 142, 165)
COMPARE_COLOR: Color = (255, 214, 10)
SWAP_COLOR: Color = (255, 69, 58)
DONE_COLOR: Color = (48, 209, 88)

SPEEDS = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
SIZES = [16, 32, 64, 100, 150, 200, 300, 400]


def value_color(value: int, max_value: int) -> Color:
    """A blue-to-magenta gradient, so the order is visible even without labels."""
    t = value / max_value if max_value else 0
    r, g, b = colorsys.hsv_to_rgb(0.62 - 0.45 * t, 0.55 + 0.25 * t, 0.95)
    return int(r * 255), int(g * 255), int(b * 255)


class Run:
    """One algorithm working through one list."""

    def __init__(self, algorithm: Algorithm, values: List[int]):
        self.algorithm = algorithm
        self.values = list(values)
        self.max_value = max(self.values, default=1)
        self.steps: Iterator[Event] = algorithm.fn(self.values)
        self.comparisons = 0
        self.writes = 0
        self.highlight: Dict[int, Color] = {}
        self.finished = False
        self.finish_rank: Optional[int] = None
        self.sweep = 0  # bars coloured green after finishing

    def step(self, count: int) -> None:
        self.highlight = {}
        if self.finished:
            self.sweep = min(len(self.values), self.sweep + max(1, len(self.values) // 30))
            return
        for _ in range(count):
            try:
                kind, i, j = next(self.steps)
            except StopIteration:
                self.finished = True
                self.highlight = {}
                return
            if kind == COMPARE:
                self.comparisons += 1
                self.highlight = {i: COMPARE_COLOR, j: COMPARE_COLOR}
            elif kind == SWAP:
                self.writes += 2
                self.highlight = {i: SWAP_COLOR, j: SWAP_COLOR}
            elif kind == SET:
                self.writes += 1
                self.highlight = {i: SWAP_COLOR}
            elif kind == SORTED:
                pass

    def draw(self, surface: pygame.Surface, rect: pygame.Rect, fonts: Dict[str, pygame.font.Font]) -> None:
        pygame.draw.rect(surface, PANEL, rect, border_radius=10)
        pad = 14
        title = fonts["title"].render(self.algorithm.name, True, TEXT)
        surface.blit(title, (rect.x + pad, rect.y + pad))
        facts = f"avg {self.algorithm.average} · worst {self.algorithm.worst} · {'stable' if self.algorithm.stable else 'unstable'}"
        surface.blit(fonts["small"].render(facts, True, MUTED), (rect.x + pad, rect.y + pad + title.get_height() + 2))
        stats = f"{self.comparisons:,} comparisons   {self.writes:,} writes"
        if self.finish_rank is not None:
            stats += f"   #{self.finish_rank} done"
        stat_img = fonts["small"].render(stats, True, DONE_COLOR if self.finished else TEXT)
        surface.blit(stat_img, (rect.right - pad - stat_img.get_width(), rect.y + pad + 4))

        top = rect.y + pad + title.get_height() + fonts["small"].get_height() + 14
        area = pygame.Rect(rect.x + pad, top, rect.width - 2 * pad, rect.bottom - pad - top)
        n = len(self.values)
        if n == 0:
            return
        gap = 1 if area.width / n >= 4 else 0
        for i, v in enumerate(self.values):
            x0 = area.x + math.floor(i * area.width / n)
            x1 = area.x + math.floor((i + 1) * area.width / n)
            h = max(2, round(v / self.max_value * area.height))
            color = self.highlight.get(i)
            if color is None:
                color = DONE_COLOR if i < self.sweep else value_color(v, self.max_value)
            pygame.draw.rect(surface, color, (x0, area.bottom - h, max(1, x1 - x0 - gap), h))


class App:
    def __init__(self, keys: Sequence[str], size: int, pattern: str, speed: int, seed: Optional[int]):
        self.keys = list(keys)
        self.size = size
        self.pattern = pattern
        self.speed = speed
        self.rng = random.Random(seed)
        self.paused = True
        self.runs: List[Run] = []
        self.started = 0.0
        self.reset()

    def reset(self) -> None:
        values = PATTERNS[self.pattern](self.size, self.rng)
        self.runs = [Run(BY_KEY[k], values) for k in self.keys]
        self.finished_count = 0
        self.started = time.perf_counter()

    def tick(self) -> None:
        if self.paused:
            return
        for run in self.runs:
            was = run.finished
            run.step(self.speed)
            if run.finished and not was:
                self.finished_count += 1
                run.finish_rank = self.finished_count

    @property
    def all_done(self) -> bool:
        return all(r.finished and r.sweep >= len(r.values) for r in self.runs)

    def draw(self, surface: pygame.Surface, fonts: Dict[str, pygame.font.Font], show_help: bool = True) -> None:
        surface.fill(BACKGROUND)
        w, h = surface.get_size()
        header = 34
        footer = 30 if show_help else 6
        n = len(self.runs)
        cols = 1 if n == 1 else 2
        rows = math.ceil(n / cols)
        margin = 12
        cell_w = (w - margin * (cols + 1)) / cols
        cell_h = (h - header - footer - margin * (rows + 1)) / rows
        status = "paused" if self.paused else f"{self.speed} steps/frame"
        head = f"{self.size} values · {self.pattern} · {status}"
        surface.blit(fonts["body"].render(head, True, MUTED), (margin, 10))
        for k, run in enumerate(self.runs):
            r, c = divmod(k, cols)
            rect = pygame.Rect(
                round(margin + c * (cell_w + margin)),
                round(header + margin + r * (cell_h + margin)),
                round(cell_w),
                round(cell_h),
            )
            run.draw(surface, rect, fonts)
        if show_help:
            keys = "SPACE start/pause · R new list · P pattern · ←/→ speed · ↑/↓ size · 1-9 algorithm · A race all"
            img = fonts["small"].render(keys, True, MUTED)
            surface.blit(img, ((w - img.get_width()) // 2, h - footer + 6))

    def handle_key(self, key: int) -> bool:
        """Returns False to quit."""
        if key in (pygame.K_ESCAPE, pygame.K_q):
            return False
        if key == pygame.K_SPACE:
            if self.all_done:
                self.reset()
            self.paused = not self.paused
        elif key == pygame.K_r:
            self.reset()
            self.paused = True
        elif key == pygame.K_p:
            names = list(PATTERNS)
            self.pattern = names[(names.index(self.pattern) + 1) % len(names)]
            self.reset()
            self.paused = True
        elif key == pygame.K_RIGHT:
            self.speed = SPEEDS[min(len(SPEEDS) - 1, SPEEDS.index(self.speed) + 1)]
        elif key == pygame.K_LEFT:
            self.speed = SPEEDS[max(0, SPEEDS.index(self.speed) - 1)]
        elif key in (pygame.K_UP, pygame.K_DOWN):
            if key == pygame.K_UP:
                self.size = next((s for s in SIZES if s > self.size), SIZES[-1])
            else:
                self.size = next((s for s in reversed(SIZES) if s < self.size), SIZES[0])
            self.reset()
            self.paused = True
        elif pygame.K_1 <= key <= pygame.K_9:
            idx = key - pygame.K_1
            if idx < len(ALGORITHMS):
                self.keys = [ALGORITHMS[idx].key]
                self.reset()
                self.paused = True
        elif key == pygame.K_a:
            self.keys = ["quick", "merge", "heap", "shell"] if len(self.keys) == 1 else [self.keys[0]]
            self.reset()
            self.paused = True
        return True


def make_fonts() -> Dict[str, pygame.font.Font]:
    names = "segoeui,helveticaneue,dejavusans,arial"
    return {
        "title": pygame.font.SysFont(names, 22, bold=True),
        "body": pygame.font.SysFont(names, 17),
        "small": pygame.font.SysFont(names, 14),
    }


def record_gif(app: App, path: str, width: int, height: int, max_frames: int, frame_ms: int) -> int:
    """Render headless and save an animated GIF. Returns the number of frames."""
    from PIL import Image

    surface = pygame.Surface((width, height))
    fonts = make_fonts()
    app.paused = False
    frames = []
    hold = 0
    while len(frames) < max_frames:
        app.tick()
        app.draw(surface, fonts, show_help=False)
        raw = pygame.image.tobytes(surface, "RGB")
        frames.append(Image.frombytes("RGB", (width, height), raw).quantize(colors=48, dither=Image.Dither.NONE))
        if app.all_done:
            hold += 1
            if hold > 25:  # keep the finished state on screen for a moment
                break
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=frame_ms, loop=0, optimize=True)
    return len(frames)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="sorting-visualizer", description="Watch sorting algorithms work, or race them.")
    p.add_argument("-a", "--algorithm", default="quick", choices=[a.key for a in ALGORITHMS], help="algorithm to show")
    p.add_argument("--race", metavar="A,B,...", help="race several algorithms on the same list, e.g. quick,merge,heap,bubble")
    p.add_argument("-n", "--size", type=int, default=100, help="number of values (default 100)")
    p.add_argument("--pattern", default="random", choices=list(PATTERNS), help="input pattern")
    p.add_argument("--speed", type=int, default=8, choices=SPEEDS, help="algorithm steps per frame")
    p.add_argument("--seed", type=int, help="random seed for a reproducible list")
    p.add_argument("--record", metavar="FILE.gif", help="render to an animated GIF instead of opening a window")
    p.add_argument("--frames", type=int, default=600, help="maximum frames to record")
    p.add_argument("--width", type=int, default=1100)
    p.add_argument("--height", type=int, default=650)
    args = p.parse_args(argv)
    if args.race:
        keys = [k.strip() for k in args.race.split(",") if k.strip()]
        unknown = [k for k in keys if k not in BY_KEY]
        if unknown:
            p.error(f"unknown algorithm(s): {', '.join(unknown)}")
        if not 1 <= len(keys) <= 6:
            p.error("race between 1 and 6 algorithms")
        args.keys = keys
    else:
        args.keys = [args.algorithm]
    if not 2 <= args.size <= 2000:
        p.error("size must be between 2 and 2000")
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.record:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    app = App(args.keys, args.size, args.pattern, args.speed, args.seed)
    if args.record:
        n = record_gif(app, args.record, args.width, args.height, args.frames, frame_ms=33)
        print(f"wrote {args.record} ({n} frames)")
        pygame.quit()
        return 0

    screen = pygame.display.set_mode((args.width, args.height), pygame.RESIZABLE)
    pygame.display.set_caption("Sorting algorithm visualizer")
    fonts = make_fonts()
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                running = app.handle_key(event.key)
        app.tick()
        app.draw(screen, fonts)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
