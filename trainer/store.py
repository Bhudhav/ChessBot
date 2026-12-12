"""One SQLite file holds games, the repertoire, drill cards, engine notes and lessons."""
import json
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY, white TEXT, black TEXT, date TEXT, result TEXT,
    event TEXT, player_color TEXT, moves TEXT
);
CREATE TABLE IF NOT EXISTS moves (
    color TEXT, pos_key TEXT, move_uci TEXT, san TEXT, line_san TEXT,
    count INTEGER, weight REAL, wins INTEGER, draws INTEGER, losses INTEGER,
    last_date TEXT, game_ids TEXT,
    PRIMARY KEY (color, pos_key, move_uci)
);
CREATE TABLE IF NOT EXISTS cards (
    color TEXT, pos_key TEXT, box INTEGER, due_session INTEGER,
    PRIMARY KEY (color, pos_key)
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS analysis (color TEXT, pos_key TEXT, data TEXT, PRIMARY KEY (color, pos_key));
CREATE TABLE IF NOT EXISTS lessons (color TEXT, pos_key TEXT, data TEXT, PRIMARY KEY (color, pos_key));
"""


def connect(path):
    if path != ":memory:":
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def get_meta(con, key, default=None):
    row = con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def set_meta(con, key, value):
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, json.dumps(value)))
    con.commit()
