"""Stockfish's view of the player's main lines: is their move the engine's choice, and how much does it cost?"""
import chess
import chess.engine

MATE = 10000  # centipawns we treat a forced mate as


def _cp(info, turn):
    return info["score"].pov(turn).score(mate_score=MATE)


def analyse_position(engine, board, played_uci, depth=18, multipv=3):
    """Compare the player's move with the engine's best. Scores are centipawns for the side to move."""
    infos = engine.analyse(board, chess.engine.Limit(depth=depth), multipv=multipv)
    if isinstance(infos, dict):
        infos = [infos]
    turn = board.turn
    best = infos[0]
    best_move = best["pv"][0]
    played = chess.Move.from_uci(played_uci)
    played_cp = next((_cp(i, turn) for i in infos if i["pv"][0] == played), None)
    if played_cp is None:  # not in the engine's top lines, so score it on its own
        after = board.copy()
        after.push(played)
        reply = engine.analyse(after, chess.engine.Limit(depth=depth))
        reply = reply[0] if isinstance(reply, list) else reply
        played_cp = -_cp(reply, after.turn)
    best_cp = _cp(best, turn)
    return {
        "engine_best_san": board.san(best_move),
        "engine_best_cp": best_cp,
        "played_san": board.san(played),
        "played_cp": played_cp,
        "cost_cp": max(best_cp - played_cp, 0),
        "engine_top": [board.san(i["pv"][0]) for i in infos],
    }


def analyse_repertoire(engine, rep, limit=20, depth=18, min_count=2):
    """Analyse the player's top move in their most important positions."""
    out = {}
    for key in rep.ranked(min_count=min_count)[:limit]:
        board = chess.Board(key + " 0 1")
        top = rep.top_move(key)
        out[key] = analyse_position(engine, board, top.move_uci, depth=depth)
    return out


def open_stockfish(path):
    return chess.engine.SimpleEngine.popen_uci(path)
