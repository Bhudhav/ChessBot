import chess

from trainer import repertoire, score, tune
from trainer.repertoire import pos_key


def test_recent_games_outweigh_old_ones(games):
    # Hold back the 8 newest games, as the tuner does: 12 old 1.d4 games vs 8 newer 1.e4 games remain.
    train, _ = score.split_holdout([g for g in games if g.player_color == "white"], 8)
    start = pos_key(chess.Board())
    flat = repertoire.build(train, "white", half_life_days=None)
    recent = repertoire.build(train, "white", half_life_days=90)
    assert flat.top_move(start).san == "d4"    # counting alone picks the old habit
    assert recent.top_move(start).san == "e4"  # recency weighting follows the switch


def test_counts_and_lines(white_rep):
    start = pos_key(chess.Board())
    e4 = white_rep.positions[start]["e2e4"]
    assert e4.count == 16 and e4.last_date.startswith("2026")
    board = chess.Board(); board.push_san("e4"); board.push_san("e5")
    assert white_rep.lines[pos_key(board)] == ["e4", "e5"]
    assert white_rep.top_move(pos_key(board)).san == "Nf3"


def test_position_never_reached_has_no_move(white_rep):
    board = chess.Board(); board.push_san("a4"); board.push_san("a5")
    assert white_rep.top_move(pos_key(board)) is None


def test_save_load_round_trip(con, white_rep):
    repertoire.save(con, white_rep)
    back = repertoire.load(con, "white")
    assert back.positions.keys() == white_rep.positions.keys()
    start = pos_key(chess.Board())
    assert back.top_move(start).move_uci == white_rep.top_move(start).move_uci


def test_unseen_positions_count_as_misses(games):
    train, test = score.split_holdout([g for g in games if g.player_color == "white"], 8)
    tiny = repertoire.build(train, "white", max_plies=2, half_life_days=90)
    r = score.hit_rate(tiny, test, max_plies=8)
    assert r["coverage"] < 1.0 and r["hit_rate"] <= r["coverage"]


def test_tuner_finds_that_recency_matters(games, tmp_path):
    grid = {"half_life_days": [None, 90], "max_plies": [8]}
    best, trials = tune.tune(games, "white", grid, n_tune=4, n_locked=8, log_path=str(tmp_path / "t.jsonl"))
    flat = next(t for t in trials if t["half_life_days"] is None)
    assert best["half_life_days"] == 90 and best["hit_rate"] > flat["hit_rate"]
    assert len((tmp_path / "t.jsonl").read_text().splitlines()) == 2


def test_tuning_never_sees_the_locked_games(games, monkeypatch):
    # The newest games are the final exam. If the tuner sees them, the final score is flattering.
    _, locked = score.split_holdout([g for g in games if g.player_color == "white"], 8)
    locked_ids = {g.id for g in locked}
    seen = set()

    def spy(given, color, n_test, max_plies, half_life_days):
        seen.update(g.id for g in given)
        return {"hit_rate": 0.0, "coverage": 0.0, "moves_tested": 0}

    monkeypatch.setattr(tune, "evaluate", spy)
    tune.tune(games, "white", {"half_life_days": [None], "max_plies": [8]}, n_tune=4, n_locked=8)
    assert seen and not (seen & locked_ids)
