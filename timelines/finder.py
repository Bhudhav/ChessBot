"""Finds a game's other timelines: moves a top player could really have played, with every move of every
line checked by Stockfish.

Stage 1: at each real move, Stockfish's top moves. Any move within `max_loss_cp` of the best, other than
the one played, starts a candidate timeline (Stockfish's own continuation). Candidates are tagged from the
boards and scores, and only tagged ones go on.
Stage 2: each candidate is replayed move by move, and every move, for both sides, is checked again on its
own: it must be within `max_loss_cp` of Stockfish's best move in that position. The line stops at the
first move that fails. Lines that end up too short are dropped.
"""
from dataclasses import dataclass

import chess

from . import tags
from .engine import MATE, move_score, top_lines


@dataclass(frozen=True)
class Settings:
    max_loss_cp: int = 30          # every move must be within 0.3 pawns of Stockfish's best
    branch_depth: int = 18         # depth for the real game's moves
    verify_depth: int = 16         # depth for checking each timeline move
    multipv: int = 3               # how many top moves to look at in each real position
    start_ply: int = 10            # skip the first 5 moves, which are opening preparation
    line_plies: int = 10           # how far each timeline goes (10 plies = 5 moves each)
    min_line_plies: int = 6        # shorter verified lines are dropped
    swing_cp: int = 100            # "changes who's better" needs at least a pawn of difference
    only_move_gap_cp: int = 150    # "only one good move": the next best is 1.5 pawns worse or more
    sacrifice_points: int = 2      # "sound sacrifice": down at least the exchange at the end
    structure_squares: int = 3     # "different pawn structure": at least 3 pawns on other squares
    min_tags: int = 1              # a timeline needs at least one reason to be interesting
    candidates_per_game: int = 12  # the most promising candidates that get checked move by move
    timelines_per_game: int = 6    # how many verified timelines to keep per game

    @classmethod
    def from_config(cls, cfg):
        return cls(**{k: v for k, v in cfg.items() if k in cls.__dataclass_fields__})


def move_label(ply, san):
    n = ply // 2 + 1
    return f"{n}. {san}" if ply % 2 == 0 else f"{n}... {san}"


def white_pov(cp, turn):
    return cp if turn == chess.WHITE else -cp


def final_eval(engine, board, depth):
    if board.is_checkmate():
        return -MATE if board.turn == chess.WHITE else MATE
    if board.is_game_over():
        return 0
    return white_pov(top_lines(engine, board, depth, 1)[0].cp, board.turn)


def verify(engine, start, pv, first_ply, s):
    """Check every move of a line on its own. Returns the moves that passed, stopping at the first that didn't."""
    board, steps = start.copy(), []
    for k, uci in enumerate(pv):
        lines = top_lines(engine, board, s.verify_depth, 2)
        if not lines:
            break
        best = lines[0]
        cp = next((l.cp for l in lines if l.move == uci), None)
        if cp is None:
            cp = move_score(engine, board, uci, s.verify_depth)
        loss = max(best.cp - cp, 0)
        if loss > s.max_loss_cp:
            break
        gap = best.cp - lines[1].cp if len(lines) > 1 else None
        move = chess.Move.from_uci(uci)
        san, ply = board.san(move), first_ply + k
        steps.append({"ply": ply, "uci": uci, "san": san, "label": move_label(ply, san), "loss_cp": loss,
                      "best_san": board.san(chess.Move.from_uci(best.move)),
                      "eval_after_white": white_pov(cp, board.turn),
                      "only_move": bool(gap is not None and gap >= s.only_move_gap_cp and best.move == uci)})
        board.push(move)
        steps[-1]["fen"] = board.fen()
    return steps


def _boards(start, ucis):
    out, b = [start.copy()], start.copy()
    for u in ucis:
        m = chess.Move.from_uci(u)
        if m not in b.legal_moves:
            break
        b.push(m)
        out.append(b.copy())
    return out


def _tags(line_boards, mover, end_white, real_board, real_white, steps, s):
    out = []
    t = tags.who_is_better(real_white, end_white, s.swing_cp)
    if t:
        out.append({"kind": "changes_who_is_better", "text": t})
    t = tags.sacrifice(line_boards, mover, s.sacrifice_points)
    if t:
        out.append({"kind": "sound_sacrifice", "text": t})
    reasons = tags.kind_of_game(line_boards[-1], real_board, s.structure_squares)
    if reasons:
        out.append({"kind": "different_kind_of_game", "text": "; ".join(reasons) + "."})
    t = tags.only_move(steps) if steps else None
    if t:
        out.append({"kind": "only_one_good_move", "text": t})
    return out


def analyse_game(game, engine, s, progress=None):
    board = chess.Board()
    boards, plies, candidates = [board.copy()], [], []
    stats = {"positions": 0, "legal_alternatives": 0, "alternatives_within_threshold": 0,
             "candidates_checked": 0, "timelines_verified": 0}

    # Stage 1: the real game, move by move.
    for i, uci in enumerate(game.moves):
        lines = top_lines(engine, board, s.branch_depth, s.multipv)
        best = lines[0]
        played = next((l for l in lines if l.move == uci), None)
        played_cp = played.cp if played else move_score(engine, board, uci, s.branch_depth)
        gap = best.cp - lines[1].cp if len(lines) > 1 else None
        move = chess.Move.from_uci(uci)
        san = board.san(move)
        plies.append({"ply": i, "uci": uci, "san": san, "label": move_label(i, san),
                      "eval_before_white": white_pov(best.cp, board.turn),
                      "loss_cp": max(best.cp - played_cp, 0),
                      "best_san": board.san(chess.Move.from_uci(best.move)),
                      "only_move": bool(gap is not None and gap >= s.only_move_gap_cp and best.move == uci)})
        stats["positions"] += 1
        if i >= s.start_ply:
            stats["legal_alternatives"] += board.legal_moves.count() - 1
            for l in lines:
                if l.move != uci and best.cp - l.cp <= s.max_loss_cp:
                    stats["alternatives_within_threshold"] += 1
                    candidates.append((i, board.copy(), l))
        board.push(move)
        boards.append(board.copy())
        if progress:
            progress(i + 1, len(game.moves))
    final = final_eval(engine, board, s.branch_depth)
    for k, p in enumerate(plies):
        p["eval_after_white"] = plies[k + 1]["eval_before_white"] if k + 1 < len(plies) else final
        p["fen"] = boards[k + 1].fen()

    def real_at(ply):
        idx = min(ply, len(plies))
        return boards[idx], (plies[idx]["eval_before_white"] if idx < len(plies) else final)

    # Pick the most promising candidates from Stockfish's own lines, before the expensive check.
    ranked = []
    for i, start, l in candidates:
        lb = _boards(start, l.pv[: s.line_plies])
        real_board, real_white = real_at(i + len(lb) - 1)
        found = _tags(lb, start.turn, white_pov(l.cp, start.turn), real_board, real_white, None, s)
        if len(found) >= s.min_tags:
            ranked.append((-len(found), -abs(white_pov(l.cp, start.turn) - real_white), i, l.move, start, l))
    ranked.sort(key=lambda r: r[:4])

    # Stage 2: check every move of the best candidates.
    timelines, per_ply = [], {}
    for _, _, i, _, start, l in ranked:
        if stats["candidates_checked"] >= s.candidates_per_game:
            break
        if per_ply.get(i, 0) >= 2:  # keep the page varied: at most two timelines from one moment
            continue
        stats["candidates_checked"] += 1
        steps = verify(engine, start, l.pv[: s.line_plies], i, s)
        if len(steps) < s.min_line_plies:
            continue
        lb = _boards(start, [st["uci"] for st in steps])
        end_white = steps[-1]["eval_after_white"]
        real_board, real_white = real_at(i + len(steps))
        found = _tags(lb, start.turn, end_white, real_board, real_white, steps, s)
        if len(found) < s.min_tags:
            continue
        stats["timelines_verified"] += 1
        per_ply[i] = per_ply.get(i, 0) + 1
        timelines.append({
            "id": f"{game.id}-{i}-{l.move}", "branch_ply": i, "mover": tags.COLOUR[start.turn],
            "start_fen": start.fen(), "branch_label": steps[0]["label"], "real_label": plies[i]["label"],
            "moves": steps, "end_eval_white": end_white, "real_eval_white": real_white,
            "real_end_ply": min(i + len(steps), len(plies)), "tags": found, "note": None,
        })

    timelines.sort(key=lambda t: (-len(t["tags"]), -abs(t["end_eval_white"] - t["real_eval_white"]), t["branch_ply"]))
    timelines = sorted(timelines[: s.timelines_per_game], key=lambda t: t["branch_ply"])
    return {"id": game.id, "label": game.label, "white": game.white, "black": game.black, "result": game.result,
            "date": game.date.isoformat() if game.date else None, "event": game.event, "round": game.round,
            "start_fen": chess.STARTING_FEN, "final_eval_white": final, "plies": plies,
            "timelines": timelines, "stats": stats}
