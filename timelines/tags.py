"""What makes a timeline interesting. Every tag is worked out in code from the boards and Stockfish's scores."""
import chess

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
COLOUR = {chess.WHITE: "White", chess.BLACK: "Black"}


def material(board, color):
    return sum(v * len(board.pieces(p, color)) for p, v in VALUES.items())


def balance(board, color):
    """Material for `color` minus material for the other side."""
    return material(board, color) - material(board, not color)


def band(cp_white):
    """Who is better, in words, from a score in centipawns for White."""
    if cp_white >= 300:
        return "White is winning"
    if cp_white > 100:
        return "White is better"
    if cp_white <= -300:
        return "Black is winning"
    if cp_white < -100:
        return "Black is better"
    return "level"


def pawns(cp):
    return f"{cp / 100:+.1f}"


def who_is_better(real_white, timeline_white, swing_cp):
    """Tag when the timeline ends with a different side better than the real game did at the same point."""
    if band(real_white) == band(timeline_white) or abs(timeline_white - real_white) < swing_cp:
        return None
    return (f"Real game at this point: {band(real_white)} ({pawns(real_white)}). "
            f"This timeline: {band(timeline_white)} ({pawns(timeline_white)}).")


def sacrifice(boards, mover, points):
    """Tag when the side that branched ends the line down `points` or more of material and the last
    move was not a capture (so it isn't just halfway through a trade)."""
    if len(boards) < 2:
        return None
    lost = balance(boards[0], mover) - balance(boards[-1], mover)
    last_was_capture = boards[-2].is_capture(boards[-1].peek()) if boards[-1].move_stack else False
    if lost >= points and not last_was_capture:
        return f"{COLOUR[mover]} gives up {lost} points of material, and Stockfish says every move still holds."
    return None


def _wing(board, color):
    sq = board.king(color)
    if sq is None:
        return None
    f = chess.square_file(sq)
    return "queenside" if f <= 2 else "kingside" if f >= 5 else None


def _opposite_kings(board):
    w, b = _wing(board, chess.WHITE), _wing(board, chess.BLACK)
    return w is not None and b is not None and w != b


def _queens_on(board):
    return bool(board.pieces(chess.QUEEN, chess.WHITE) or board.pieces(chess.QUEEN, chess.BLACK))


def kind_of_game(end, real, structure_squares):
    """Reasons the timeline's position is a different kind of game from the real one at the same point."""
    reasons = []
    if _queens_on(end) != _queens_on(real):
        reasons.append("Queens come off in this timeline" if _queens_on(real) else "Queens stay on in this timeline")
    if _opposite_kings(end) != _opposite_kings(real):
        reasons.append("Kings end up on opposite wings" if _opposite_kings(end) else "Kings end up on the same wing")
    moved = 0
    for color in (chess.WHITE, chess.BLACK):
        moved += len(end.pieces(chess.PAWN, color) - real.pieces(chess.PAWN, color))
    if moved >= structure_squares:
        reasons.append(f"A different pawn structure ({moved} pawns on other squares)")
    return reasons


def only_move(steps):
    """Tag when, somewhere in the line, only one move kept the position (every other was much worse)."""
    for s in steps:
        if s.get("only_move"):
            return f"Only one good move at {s['label']}: every other move was much worse."
    return None
