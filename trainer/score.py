"""How well does the repertoire predict the player's real moves in games it has not seen?"""
import chess

from .repertoire import build, pos_key


def split_holdout(games, n_test):
    """Oldest games train the tree. The newest n_test games test it."""
    games = sorted(games, key=lambda g: (g.date is not None, g.date, g.id))
    if n_test <= 0 or n_test >= len(games):
        raise ValueError(f"need more than {n_test} games to hold {n_test} back, have {len(games)}")
    return games[:-n_test], games[-n_test:]


def visible_to_tuner(games, color, n_locked):
    """The player's games in this colour minus the newest n_locked. Only the final score sees those."""
    visible, _ = split_holdout([g for g in games if g.player_color == color], n_locked)
    return visible


def hit_rate(rep, test_games, max_plies):
    """Share of the player's moves (within max_plies) where the tree's top move is the move they played.

    A position the tree never saw counts as a miss, so a shallow tree can't look good by guessing less.
    """
    want_turn = chess.WHITE if rep.color == "white" else chess.BLACK
    total = hits = covered = 0
    for g in test_games:
        if g.player_color != rep.color:
            continue
        board = chess.Board()
        for uci in g.moves[:max_plies]:
            if board.turn == want_turn:
                total += 1
                top = rep.top_move(pos_key(board))
                if top is not None:
                    covered += 1
                    hits += top.move_uci == uci
            board.push(chess.Move.from_uci(uci))
    return {"hit_rate": hits / total if total else 0.0, "coverage": covered / total if total else 0.0,
            "moves_tested": total}


def evaluate(games, color, n_test, max_plies, half_life_days):
    """Build the tree from everything older than the newest n_test games, then score it on those."""
    train, test = split_holdout([g for g in games if g.player_color == color], n_test)
    rep = build(train, color, max_plies=max_plies, half_life_days=half_life_days)
    return hit_rate(rep, test, max_plies)
