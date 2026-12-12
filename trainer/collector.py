"""Reads PGN files and keeps one player's games, without duplicates."""
import datetime as dt
import hashlib
import io
import json
from dataclasses import dataclass, field

import chess
import chess.pgn


@dataclass
class Game:
    id: str
    white: str
    black: str
    date: dt.date | None
    result: str
    event: str
    player_color: str  # "white" or "black"
    moves: list = field(default_factory=list)  # UCI strings

    def player_score(self):
        """1 for a win, 0.5 for a draw, 0 for a loss, None if unknown, from the player's side."""
        if self.result == "1/2-1/2":
            return 0.5
        if self.result in ("1-0", "0-1"):
            white_won = self.result == "1-0"
            return 1.0 if white_won == (self.player_color == "white") else 0.0
        return None


def parse_date(text):
    """PGN dates look like 2026.11.24. Unknown parts are '??'. Returns None if not a full date."""
    try:
        y, m, d = (int(p) for p in (text or "").split("."))
        return dt.date(y, m, d)
    except (ValueError, TypeError):
        return None


def game_id(white, black, date_text, uci_moves):
    key = json.dumps([white, black, date_text, uci_moves[:40]])
    return hashlib.sha1(key.encode()).hexdigest()[:10]


def read_games(pgn_text, player):
    """Yield the player's games from PGN text. `player` matches part of a name, ignoring case."""
    needle = player.lower()
    stream = io.StringIO(pgn_text)
    seen = set()
    while True:
        game = chess.pgn.read_game(stream)
        if game is None:
            break
        if game.errors:  # python-chess found an illegal or unreadable move
            continue
        if game.board().fen() != chess.STARTING_FEN:  # Chess960 / Freestyle or a set-up position
            continue
        h = game.headers
        white, black = h.get("White", ""), h.get("Black", "")
        in_white, in_black = needle in white.lower(), needle in black.lower()
        if in_white == in_black:  # not their game, or a name clash we can't resolve
            continue
        uci = [m.uci() for m in game.mainline_moves()]
        gid = game_id(white, black, h.get("Date", ""), uci)
        if gid in seen:
            continue
        seen.add(gid)
        yield Game(gid, white, black, parse_date(h.get("Date")), h.get("Result", "*"),
                   h.get("Event", ""), "white" if in_white else "black", uci)


def save_games(con, games):
    added = 0
    for g in games:
        cur = con.execute(
            "INSERT OR IGNORE INTO games VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (g.id, g.white, g.black, g.date.isoformat() if g.date else None, g.result,
             g.event, g.player_color, json.dumps(g.moves)))
        added += cur.rowcount
    con.commit()
    return added


def load_games(con, color=None):
    sql, args = "SELECT * FROM games", ()
    if color:
        sql, args = sql + " WHERE player_color = ?", (color,)
    out = []
    for r in con.execute(sql, args):
        out.append(Game(r["id"], r["white"], r["black"],
                        dt.date.fromisoformat(r["date"]) if r["date"] else None,
                        r["result"], r["event"], r["player_color"], json.loads(r["moves"])))
    return sorted(out, key=lambda g: (g.date or dt.date.min, g.id))
