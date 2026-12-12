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
