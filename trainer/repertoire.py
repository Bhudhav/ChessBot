"""The move tree: for each position, what the player chose and how often."""
import json
from dataclasses import dataclass, field

import chess


def pos_key(board):
    """FEN without the move counters, so the same position reached by different move orders matches."""
    return " ".join(board.fen().split()[:4])


@dataclass
class MoveStat:
    move_uci: str
    san: str
    count: int = 0
    weight: float = 0.0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    last_date: str | None = None
    game_ids: list = field(default_factory=list)

    def score_pct(self):
        n = self.wins + self.draws + self.losses
        return round(100 * (self.wins + 0.5 * self.draws) / n) if n else None


class Repertoire:
    def __init__(self, color):
        self.color = color
        self.positions = {}   # pos_key -> {move_uci: MoveStat}
        self.lines = {}       # pos_key -> SAN moves that first reached it

    def top_move(self, key):
        """The move with the most weight in this position, or None if the player never reached it."""
        stats = self.positions.get(key)
        if not stats:
            return None
        return max(stats.values(), key=lambda s: (s.weight, s.count, s.move_uci))

    def ranked(self, min_count=1):
        """Positions the player has to move in, most important first."""
        rows = []
        for key, stats in self.positions.items():
            total_w = sum(s.weight for s in stats.values())
            total_n = sum(s.count for s in stats.values())
            if total_n >= min_count:
                rows.append((total_w, total_n, key))
        # Most weight first. On a tie, the earlier position in the game comes first.
        rows.sort(key=lambda r: (-r[0], -r[1], len(self.lines.get(r[2], [])), r[2]))
        return [key for _, _, key in rows]


def recency_weight(game_date, as_of, half_life_days):
    """1.0 for a game played on as_of, halving every half_life_days. No half-life means every game counts the same."""
    if half_life_days is None:
        return 1.0
    if game_date is None or as_of is None:
        return 0.5 ** 10  # undated games count for almost nothing
    age = max((as_of - game_date).days, 0)
    return 0.5 ** (age / half_life_days)


def build(games, color, max_plies=16, half_life_days=None, as_of=None):
    """Build the repertoire for one colour from the player's games."""
    games = [g for g in games if g.player_color == color]
    if as_of is None:
        dated = [g.date for g in games if g.date]
        as_of = max(dated) if dated else None
    rep = Repertoire(color)
    want_turn = chess.WHITE if color == "white" else chess.BLACK
    for g in games:
        w = recency_weight(g.date, as_of, half_life_days)
        score = g.player_score()
        board, line = chess.Board(), []
        for ply, uci in enumerate(g.moves[:max_plies]):
            move = chess.Move.from_uci(uci)
            if board.turn == want_turn:
                key = pos_key(board)
                rep.lines.setdefault(key, list(line))
                san = board.san(move)
                stat = rep.positions.setdefault(key, {}).setdefault(uci, MoveStat(uci, san))
                stat.count += 1
                stat.weight += w
                if score == 1.0: stat.wins += 1
                elif score == 0.5: stat.draws += 1
                elif score == 0.0: stat.losses += 1
                d = g.date.isoformat() if g.date else None
                if d and (stat.last_date is None or d > stat.last_date):
                    stat.last_date = d
                stat.game_ids.append(g.id)
            line.append(board.san(move))
            board.push(move)
    return rep


def save(con, rep):
    con.execute("DELETE FROM moves WHERE color = ?", (rep.color,))
    for key, stats in rep.positions.items():
        for s in stats.values():
            con.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (rep.color, key, s.move_uci, s.san, json.dumps(rep.lines.get(key, [])),
                         s.count, s.weight, s.wins, s.draws, s.losses, s.last_date, json.dumps(s.game_ids)))
    con.commit()


def load(con, color):
    rep = Repertoire(color)
    for r in con.execute("SELECT * FROM moves WHERE color = ?", (color,)):
        s = MoveStat(r["move_uci"], r["san"], r["count"], r["weight"], r["wins"], r["draws"],
                     r["losses"], r["last_date"], json.loads(r["game_ids"]))
        rep.positions.setdefault(r["pos_key"], {})[s.move_uci] = s
        rep.lines[r["pos_key"]] = json.loads(r["line_san"])
    return rep
