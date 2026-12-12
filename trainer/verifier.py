"""Checks a lesson against the data before anyone sees it. Code checks facts; the model's words get no trust."""
import re

import chess

# A chess move written the usual way: Nf3, exd5, O-O, e8=Q+ ...
SAN_TOKEN = re.compile(r"(?<![\w-])(O-O-O|O-O|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?)(?![\w-])")


def legal_sans(board):
    return {board.san(m).rstrip("+#") for m in board.legal_moves}


def verify_lesson(lesson, rep, key, games_by_id):
    """Return a list of problems. An empty list means the lesson passed.

    lesson: {"move_san": str, "times_played": int, "games": [game ids], "text": str}
    """
    problems = []
    stats = rep.positions.get(key)
    if not stats:
        return ["the player never reached this position"]
    board = chess.Board(key + " 0 1")
    by_san = {s.san.rstrip("+#"): s for s in stats.values()}

    move_san = str(lesson.get("move_san", "")).rstrip("+#")
    stat = by_san.get(move_san)
    if stat is None:
        problems.append(f"move_san {move_san!r} is not a move the player chose here (they played {sorted(by_san)})")
    elif lesson.get("times_played") != stat.count:
        problems.append(f"times_played is {lesson.get('times_played')}, the data says {stat.count}")

    for gid in lesson.get("games", []):
        if gid not in games_by_id:
            problems.append(f"game {gid} does not exist")
        elif stat is not None and gid not in stat.game_ids:
            problems.append(f"game {gid} does not reach this position and play {move_san}")
    if not lesson.get("games"):
        problems.append("the lesson cites no games")

    # Every move the text mentions must be from the line so far, legal now, or a legal reply to the player's move.
    allowed = {s.rstrip("+#") for s in rep.lines.get(key, [])} | legal_sans(board)
    if stat is not None:
        after = board.copy()
        after.push(chess.Move.from_uci(stat.move_uci))
        allowed |= legal_sans(after)
    for token in SAN_TOKEN.findall(lesson.get("text", "")):
        if token.rstrip("+#") not in allowed:
            problems.append(f"the text mentions {token}, which is not legal here or in the line")
    if not str(lesson.get("text", "")).strip():
        problems.append("the lesson has no text")
    return problems
