"""Stand-ins for Stockfish and the Claude API, so tests never call real services."""
import json
from types import SimpleNamespace

import chess
import chess.engine


class FakeEngine:
    """Scores every legal move from a dict {uci: centipawns}; anything else scores `default`."""

    def __init__(self, scores, default=-50):
        self.scores, self.default = scores, default

    def analyse(self, board, limit, multipv=1):
        moves = sorted(board.legal_moves, key=lambda m: -self.scores.get(m.uci(), self.default))
        infos = [{"pv": [m], "score": chess.engine.PovScore(chess.engine.Cp(self.scores.get(m.uci(), self.default)), board.turn)}
                 for m in moves[:multipv]]
        return infos if multipv > 1 else infos[0]


class FakeClient:
    """A stand-in language model: returns the replies you give it, one per call, and remembers the prompts."""

    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        text = self.replies.pop(0)
        return text if isinstance(text, str) else json.dumps(text)
