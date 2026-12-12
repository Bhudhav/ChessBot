"""Writes tests/fixtures/sample.pgn: made-up games for a made-up player.

"Test Player" switched openings over time on purpose: mostly 1.d4 in 2025,
then 1.e4 in 2026. That gives the tuner something real to find, because
recent games should count more than old ones.
"""
import datetime as dt
import os
import chess
import chess.pgn

HERE = os.path.dirname(__file__)

WHITE_OLD = [  # 2025: 1.d4
    "d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7 e3 O-O",
    "d4 Nf6 c4 e6 Nf3 d5 Nc3 Be7 Bf4 O-O",
    "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O",
    "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5",
]
WHITE_NEW = [  # 2026: 1.e4
    "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7",
    "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6",
    "e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7 e5 Nfd7",
    "e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 Nd7",
]
BLACK = [  # Test Player has Black
    "e4 e5 Nf3 Nc6 Bb5 Nf6 O-O Nxe4 d4 Nd6",
    "d4 Nf6 c4 e6 Nf3 d5 Nc3 Be7 Bf4 O-O",
    "c4 e5 Nc3 Nf6 Nf3 Nc6 g3 d5 cxd5 Nxd5",
    "e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Bc5 c3 d6",
]
RESULTS = ["1-0", "1/2-1/2", "0-1", "1/2-1/2", "1-0"]


def make_game(sans, white, black, date, result, event):
    game = chess.pgn.Game()
    game.headers.update({"Event": event, "Site": "Test", "Date": date.strftime("%Y.%m.%d"),
                         "Round": "1", "White": white, "Black": black, "Result": result})
    node, board = game, chess.Board()
    for san in sans.split():
        move = board.parse_san(san)  # raises if a line is illegal
        node = node.add_variation(move)
        board.push(move)
    return game


def build():
    games, day, i = [], dt.date(2025, 1, 10), 0
    for rep in range(3):  # old white games, three rounds
        for line in WHITE_OLD:
            games.append(make_game(line, "Test Player", f"Opponent {i % 7}", day, RESULTS[i % 5], "Old Open"))
            day += dt.timedelta(days=9); i += 1
    for rep in range(3):  # black games across both years
        for line in BLACK:
            games.append(make_game(line, f"Opponent {i % 7}", "Test Player", day, RESULTS[i % 5], "Mixed Open"))
            day += dt.timedelta(days=11); i += 1
    day = dt.date(2026, 2, 1)
    for rep in range(4):  # new white games, four rounds, the most recent
        for line in WHITE_NEW:
            games.append(make_game(line, "Test Player", f"Opponent {i % 7}", day, RESULTS[i % 5], "New Open"))
            day += dt.timedelta(days=8); i += 1
    # one game Test Player did not play, and one exact duplicate
    games.append(make_game("e4 e5 Nf3 Nc6", "Someone Else", "Another Person", day, "1-0", "Other"))
    games.append(games[0])
    return games


if __name__ == "__main__":
    path = os.path.join(HERE, "sample.pgn")
    with open(path, "w", encoding="utf-8") as f:
        for g in build():
            print(g, file=f, end="\n\n")
    print("wrote", path)
