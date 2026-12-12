import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

from trainer import collector, repertoire, store  # noqa: E402

PLAYER = "Test Player"


@pytest.fixture
def pgn_text():
    with open(os.path.join(ROOT, "tests", "fixtures", "sample.pgn"), encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def games(pgn_text):
    return list(collector.read_games(pgn_text, PLAYER))


@pytest.fixture
def con():
    return store.connect(":memory:")


@pytest.fixture
def white_rep(games):
    return repertoire.build(games, "white", max_plies=16, half_life_days=90)
