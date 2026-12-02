"""Headless smoke tests for the pygame front end."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from sorting_visualizer.app import App, make_fonts, parse_args, record_gif  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def pygame_session():
    pygame.init()
    yield
    pygame.quit()


def run_to_end(app: App, limit: int = 20_000) -> None:
    app.paused = False
    for _ in range(limit):
        app.tick()
        if app.all_done:
            return
    raise AssertionError("did not finish")


def test_race_finishes_sorted_and_ranked():
    app = App(["quick", "merge", "heap", "bubble"], 40, "random", 16, seed=1)
    surface = pygame.Surface((800, 500))
    fonts = make_fonts()
    run_to_end(app)
    app.draw(surface, fonts)
    for run in app.runs:
        assert run.values == sorted(run.values)
    ranks = sorted(r.finish_rank for r in app.runs)
    assert ranks == [1, 2, 3, 4]
    assert app.runs[3].finish_rank == 4  # bubble sort comes last on 40 shuffled values


def test_keys():
    app = App(["quick"], 50, "random", 8, seed=2)
    assert app.paused
    app.handle_key(pygame.K_SPACE)
    assert not app.paused
    app.handle_key(pygame.K_RIGHT)
    assert app.speed == 16
    app.handle_key(pygame.K_UP)
    assert app.size == 64 and app.paused
    app.handle_key(pygame.K_p)
    assert app.pattern == "nearly sorted"
    app.handle_key(pygame.K_3)
    assert app.keys == ["insertion"]
    app.handle_key(pygame.K_a)
    assert len(app.runs) == 4
    assert app.handle_key(pygame.K_ESCAPE) is False


def test_record_gif(tmp_path):
    app = App(["merge"], 16, "reversed", 64, seed=3)
    out = tmp_path / "merge.gif"
    frames = record_gif(app, str(out), 320, 200, max_frames=200, frame_ms=33)
    assert out.stat().st_size > 0
    assert 1 < frames < 200


def test_cli_validation():
    assert parse_args(["--race", "quick,heap"]).keys == ["quick", "heap"]
    with pytest.raises(SystemExit):
        parse_args(["--race", "quick,nope"])
    with pytest.raises(SystemExit):
        parse_args(["-n", "1"])
