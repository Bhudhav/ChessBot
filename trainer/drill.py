"""Leitner-box drill. Right answers move a card up a box and it comes back later. Wrong answers send it to box 1."""
import chess

from .repertoire import pos_key  # noqa: F401  (handy for callers)

BOXES = 5


def interval(box):
    return 2 ** (box - 1)  # box 1 every session, box 2 every 2nd, box 3 every 4th ...


def sync_cards(con, rep, min_count=1):
    """Make sure every important position has a card. Existing progress is kept."""
    keys = rep.ranked(min_count=min_count)
    for key in keys:
        con.execute("INSERT OR IGNORE INTO cards VALUES (?, ?, 1, 0)", (rep.color, key))
    con.commit()
    return len(keys)


def due_cards(con, color, session):
    rows = con.execute("SELECT pos_key FROM cards WHERE color = ? AND due_session <= ?", (color, session))
    return [r["pos_key"] for r in rows]


def check_answer(rep, key, answer_san):
    """True if the answer is the player's main move here. Returns (correct, main move SAN)."""
    board = chess.Board(key + " 0 1")
    top = rep.top_move(key)
    try:
        move = board.parse_san(answer_san.strip())
    except ValueError:
        return False, top.san
    return move.uci() == top.move_uci, top.san


def record(con, color, key, correct, session):
    box = con.execute("SELECT box FROM cards WHERE color = ? AND pos_key = ?", (color, key)).fetchone()["box"]
    box = min(box + 1, BOXES) if correct else 1
    con.execute("UPDATE cards SET box = ?, due_session = ? WHERE color = ? AND pos_key = ?",
                (box, session + interval(box), color, key))
    con.commit()
    return box


def run(con, rep, session, lessons=None, ask=input, say=print, limit=10):
    """Interactive drill. `ask` and `say` can be swapped for tests."""
    lessons = lessons or {}
    right = wrong = 0
    order = {key: i for i, key in enumerate(rep.ranked())}  # most-played positions first
    due = sorted(due_cards(con, rep.color, session), key=lambda k: order.get(k, len(order)))
    for key in due[:limit]:
        board = chess.Board(key + " 0 1")
        line = " ".join(rep.lines.get(key, [])) or "(start)"
        say(f"\nLine: {line}\n{board.unicode(borders=False, orientation=board.turn)}\nYou are {rep.color}. Your move (or q):")
        answer = ask("> ")
        if answer.strip().lower() == "q":
            break
        correct, main = check_answer(rep, key, answer)
        top = rep.top_move(key)
        if correct:
            right += 1
            say(f"Yes. {main}, played {top.count} times.")
        else:
            wrong += 1
            say(f"The main move is {main}, played {top.count} times.")
            if key in lessons:
                say(lessons[key]["text"])
        record(con, rep.color, key, correct, session)
    return {"right": right, "wrong": wrong}
