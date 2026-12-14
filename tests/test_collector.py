import datetime as dt

from trainer import collector


def test_keeps_only_the_players_games_and_drops_the_duplicate(games):
    assert len(games) == 40  # 42 in the file, minus one other game and one duplicate
    assert all("Test Player" in (g.white if g.player_color == "white" else g.black) for g in games)


def test_colours_and_scores_are_from_the_players_side(games):
    g = next(x for x in games if x.player_color == "black" and x.result == "0-1")
    assert g.player_score() == 1.0


def test_illegal_game_is_skipped():
    bad = '[White "Test Player"]\n[Black "X"]\n[Result "*"]\n\n1. e4 e5 2. Ke3 *\n\n'
    assert list(collector.read_games(bad, "Test Player")) == []


def test_unknown_date_becomes_none():
    assert collector.parse_date("2026.??.??") is None
    assert collector.parse_date("2026.11.24") == dt.date(2026, 11, 24)


def test_save_and_load_round_trip(con, games):
    assert collector.save_games(con, games) == 40
    assert collector.save_games(con, games) == 0  # already there
    loaded = collector.load_games(con, "white")
    assert len(loaded) == 28 and loaded == sorted(loaded, key=lambda g: (g.date, g.id))


CHESS960 = """[Event "Freestyle Test"]
[White "Test Player"]
[Black "X"]
[Result "*"]
[Variant "Chess960"]
[SetUp "1"]
[FEN "bqnbrkrn/pppppppp/8/8/8/8/PPPPPPPP/BQNBRKRN w GEge - 0 1"]

1. e4 e5 2. Ng3 Ng6 *

"""

NORMAL_WITH_FEN = """[Event "Normal Test"]
[White "Test Player"]
[Black "X"]
[Result "*"]
[SetUp "1"]
[FEN "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"]

1. e4 e5 *

"""


def test_chess960_game_is_skipped():
    # 1.e4 e5 is also legal from the normal start, so without the check it would slip into the tree.
    assert list(collector.read_games(CHESS960, "Test Player")) == []


def test_standard_start_with_fen_header_is_kept():
    games = list(collector.read_games(NORMAL_WITH_FEN, "Test Player"))
    assert len(games) == 1 and games[0].moves == ["e2e4", "e7e5"]
