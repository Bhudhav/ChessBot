import datetime as dt

from timelines import pgn


def test_reads_every_game_once(games):
    assert len(games) == 41  # 42 in the file, minus one duplicate


def test_player_filter_still_works(pgn_text):
    assert len(list(pgn.read_games(pgn_text, player="Test Player"))) == 40


def test_illegal_game_is_skipped():
    bad = '[White "A"]\n[Black "B"]\n[Result "*"]\n\n1. e4 e5 2. Ke3 *\n\n'
    assert list(pgn.read_games(bad)) == []


def test_unknown_date_becomes_none():
    assert pgn.parse_date("2026.??.??") is None
    assert pgn.parse_date("2026.11.24") == dt.date(2026, 11, 24)


def test_round_and_result_are_kept():
    text = '[Event "Match"]\n[Round "10"]\n[White "A"]\n[Black "B"]\n[Result "0-1"]\n\n1. e4 e5 0-1\n\n'
    g = next(pgn.read_games(text))
    assert (g.round, g.result, g.white, g.black, g.moves) == ("10", "0-1", "A", "B", ["e2e4", "e7e5"])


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
    # 1.e4 e5 is also legal from the normal start, so without the check it would slip through.
    assert list(pgn.read_games(CHESS960)) == []


def test_standard_start_with_fen_header_is_kept():
    games = list(pgn.read_games(NORMAL_WITH_FEN))
    assert len(games) == 1 and games[0].moves == ["e2e4", "e7e5"]
