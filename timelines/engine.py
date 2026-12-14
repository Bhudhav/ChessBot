"""A thin layer over Stockfish (through python-chess). Every score is in centipawns for the side to move."""
from dataclasses import dataclass

import chess
import chess.engine

MATE = 100_000  # a forced mate, in centipawns


@dataclass
class Line:
    move: str      # UCI of the first move
    cp: int        # score after that move with best play, for the side to move
    pv: list       # UCI moves, starting with `move`


def _cp(info, turn):
    return info["score"].pov(turn).score(mate_score=MATE)


def top_lines(engine, board, depth, multipv):
    """Stockfish's best `multipv` moves here, best first."""
    infos = engine.analyse(board, chess.engine.Limit(depth=depth), multipv=multipv)
    if isinstance(infos, dict):
        infos = [infos]
    return [Line(i["pv"][0].uci(), _cp(i, board.turn), [m.uci() for m in i["pv"]]) for i in infos if i.get("pv")]


def move_score(engine, board, uci, depth):
    """The score of one particular move, when it isn't among the top lines."""
    move = chess.Move.from_uci(uci)
    infos = engine.analyse(board, chess.engine.Limit(depth=depth), multipv=1, root_moves=[move])
    info = infos[0] if isinstance(infos, list) else infos
    return _cp(info, board.turn)


def open_stockfish(path, threads=None, hash_mb=None):
    engine = chess.engine.SimpleEngine.popen_uci(path)
    options = {}
    if threads:
        options["Threads"] = threads
    if hash_mb:
        options["Hash"] = hash_mb
    if options:
        engine.configure(options)
    return engine
