"""Stand-ins for Stockfish and Claude, so tests never call real services."""
import json

import chess
import chess.engine


def key(board):
    """A position without the move counters, so the same position always gets the same key."""
    return " ".join(board.fen().split()[:4])


class FakeEngine:
    """A tiny stand-in for Stockfish.

    scores[key][uci] is the score in centipawns, for the side to move, of playing that move there.
    Moves not listed score `default`. A principal variation follows the best move greedily,
    unless pvs[(key, uci)] spells one out (useful for planting a bad move inside a line).
    """

    def __init__(self, scores=None, pvs=None, default=0, pv_len=12):
        self.scores, self.pvs, self.default, self.pv_len = scores or {}, pvs or {}, default, pv_len
        self.calls = 0

    def score(self, board, move):
        return self.scores.get(key(board), {}).get(move.uci(), self.default)

    def ranked(self, board, root_moves=None):
        moves = list(root_moves) if root_moves else list(board.legal_moves)
        return sorted(moves, key=lambda m: (-self.score(board, m), m.uci()))

    def line(self, board, first, n):
        pv, b = [first], board.copy()
        b.push(first)
        while len(pv) < n and not b.is_game_over():
            m = self.ranked(b)[0]
            pv.append(m)
            b.push(m)
        return pv

    def analyse(self, board, limit, multipv=None, root_moves=None, **kwargs):
        self.calls += 1
        infos = []
        for m in self.ranked(board, root_moves)[: (multipv or 1)]:
            planted = self.pvs.get((key(board), m.uci()))
            pv = [chess.Move.from_uci(u) for u in planted] if planted else self.line(board, m, self.pv_len)
            infos.append({"pv": pv, "score": chess.engine.PovScore(chess.engine.Cp(self.score(board, m)), board.turn)})
        return infos if multipv is not None else infos[0]

    def quit(self):
        pass


class FakeClient:
    """A stand-in language model: returns the replies you give it, one per call, and remembers the prompts."""

    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        text = self.replies.pop(0)
        return text if isinstance(text, str) else json.dumps(text)
