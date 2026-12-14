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


def test_doubled_windows_line_endings_still_read_as_one_game(tmp_path):
    # Seen on Windows: \r\n written in text mode becomes \r\r\n, which Python reads as a blank line
    # between the headers and the moves, splitting one game into two.
    text = ('[Event "WCC"]\n[Round "1.1"]\n[White "A"]\n[Black "B"]\n[Result "1/2-1/2"]\n\n'
            '1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 1/2-1/2\n')
    path = tmp_path / "w.pgn"
    path.write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\r\n").encode())
    games = pgn.read_files([str(path)])
    assert len(games) == 1 and games[0].round == "1.1" and len(games[0].moves) == 6


def test_extra_blank_lines_after_the_headers_keep_the_game_whole(tmp_path):
    # The real Game 1 broadcast file has two blank lines between its headers and its moves. A PGN reader
    # takes the second one as the end of the game, which split Game 1 into headers-only and a nameless game.
    text = ('[Event "WCC"]\r\n[Round "1.1"]\r\n[White "A"]\r\n[Black "B"]\r\n[Result "1/2-1/2"]\r\n\r\n \r\n\r\n'
            '1. e4 {[%clk 1:59:50]}  e5 2. Nf3 Nc6 1/2-1/2\r\n\r\n\r\n'
            '[Event "WCC"]\r\n[Round "2.1"]\r\n[White "B"]\r\n[Black "A"]\r\n[Result "*"]\r\n\r\n1. d4 *\r\n')
    path = tmp_path / "g.pgn"
    path.write_bytes(text.encode())
    games = pgn.read_files([str(path)])
    assert [(g.round, len(g.moves)) for g in games] == [("1.1", 4), ("2.1", 1)]
