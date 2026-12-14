import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

from timelines import pgn  # noqa: E402


@pytest.fixture
def pgn_text():
    with open(os.path.join(ROOT, "tests", "fixtures", "sample.pgn"), encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def games(pgn_text):
    return list(pgn.read_games(pgn_text))
