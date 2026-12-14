"""Reads PGN files: every standard game once, with its players, round, result and moves."""
import datetime as dt
import hashlib
import io
import json
import re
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
    round: str
    moves: list = field(default_factory=list)  # UCI strings

    @property
    def label(self):
        """'Game 10' when the round is a plain number, otherwise the players."""
        r = (self.round or "").split(".")[0]
        return f"Game {r}" if r.isdigit() else f"{self.white} vs {self.black}"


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


def read_games(pgn_text, player=None):
    """Yield each game in the PGN text once. `player`, if given, keeps games where that name
    (any part, ignoring case) is White or Black."""
    needle = (player or "").lower()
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
        if needle and needle not in white.lower() and needle not in black.lower():
            continue
        uci = [m.uci() for m in game.mainline_moves()]
        if not uci:
            continue
        gid = game_id(white, black, h.get("Date", ""), uci)
        if gid in seen:
            continue
        seen.add(gid)
        yield Game(gid, white, black, parse_date(h.get("Date")), h.get("Result", "*"),
                   h.get("Event", ""), h.get("Round", ""), uci)


def clean_text(raw):
    """PGN bytes to text: drop a BOM and make every line ending a plain \n. Files copied around on
    Windows can end lines with \r\r\n, which would otherwise read as a blank line and split a game."""
    text = raw.decode("utf-8-sig", errors="replace")
    text = text.replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
    # Some broadcast files put two or more blank lines between the headers and the moves. A PGN reader
    # takes the second blank line as the end of the game, so squeeze every run of blank lines into one.
    return re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", text)


def read_files(paths, player=None):
    """All games from several PGN files, each once, in round order where rounds are numbers."""
    out, seen = [], set()
    for path in paths:
        with open(path, "rb") as f:
            for g in read_games(clean_text(f.read()), player):
                if g.id not in seen:
                    seen.add(g.id)
                    out.append(g)

    def order(g):
        r = (g.round or "").split(".")[0]
        return (0, int(r), g.id) if r.isdigit() else (1, 0, g.id)
    return sorted(out, key=order)
