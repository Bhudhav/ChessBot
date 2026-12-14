from dataclasses import replace

import chess

from fakes import FakeEngine, key
from timelines import finder
from timelines.pgn import Game

RUY = "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6"
S = finder.Settings(start_ply=0, min_tags=0, line_plies=6, min_line_plies=4,
                    candidates_per_game=100, timelines_per_game=100)


def board_after(sans):
    b = chess.Board()
    for s in sans.split():
        b.push_san(s)
    return b


def make_game(sans):
    b, ucis = chess.Board(), []
    for s in sans.split():
        m = b.parse_san(s)
        ucis.append(m.uci())
        b.push(m)
    return Game(id="g1", white="W Player", black="B Player", date=None, result="1/2-1/2",
                event="Test", round="1", moves=ucis)


def at(report, ply):
    return [t for t in report["timelines"] if t["branch_ply"] == ply]


def test_alternatives_must_be_within_threshold():
    # Before 3.Bb5: Bb5 (played) +0.40, Bc4 +0.20 (0.2 worse: allowed), d4 0.00 (0.4 worse: not allowed).
    pos = key(board_after("e4 e5 Nf3 Nc6"))
    eng = FakeEngine({pos: {"f1b5": 40, "f1c4": 20, "d2d4": 0}}, default=-100)
    report = finder.analyse_game(make_game(RUY), eng, S)
    assert {t["moves"][0]["san"] for t in at(report, 4)} == {"Bc4"}


def test_the_real_move_is_never_offered_as_a_timeline():
    report = finder.analyse_game(make_game(RUY), FakeEngine(), S)
    assert report["timelines"]
    for t in report["timelines"]:
        assert t["moves"][0]["uci"] != report["plies"][t["branch_ply"]]["uci"]


def test_every_move_in_a_timeline_is_checked_by_the_engine():
    # Three plies into the Bc4 timeline sits 4...Ng4, which Stockfish says loses a full pawn. The line must stop there.
    start = board_after("e4 e5 Nf3 Nc6")
    planted = ["f1c4", "g8f6", "d2d3", "f6g4"]
    third = start.copy()
    for u in planted[:3]:
        third.push_uci(u)
    eng = FakeEngine({key(start): {"f1b5": 40, "f1c4": 30}, key(third): {"f6g4": -100}},
                     pvs={(key(start), "f1c4"): planted}, default=0)

    assert not at(finder.analyse_game(make_game(RUY), eng, replace(S, min_line_plies=4)), 4)

    kept = at(finder.analyse_game(make_game(RUY), eng, replace(S, min_line_plies=3)), 4)[0]
    assert [m["uci"] for m in kept["moves"]] == planted[:3]
    assert all(m["loss_cp"] <= S.max_loss_cp for m in kept["moves"])


def test_only_move_in_the_real_game_is_marked():
    pos = key(board_after("e4 e5 Nf3"))
    eng = FakeEngine({pos: {"b8c6": 50}}, default=-150)  # every other move is 2 pawns worse
    report = finder.analyse_game(make_game(RUY), eng, S)
    assert report["plies"][3]["only_move"] is True
    assert report["plies"][2]["only_move"] is False


def test_evaluations_are_from_whites_side():
    pos = key(board_after("e4 e5 Nf3"))  # Black to move, Black is better by half a pawn
    eng = FakeEngine({pos: {"b8c6": 50}}, default=0)
    report = finder.analyse_game(make_game(RUY), eng, S)
    assert report["plies"][3]["eval_before_white"] == -50
    assert report["plies"][2]["eval_after_white"] == -50


def test_timelines_without_an_interesting_tag_are_dropped():
    report = finder.analyse_game(make_game(RUY), FakeEngine(), replace(S, min_tags=1, structure_squares=99))
    assert report["timelines"] == []
    assert report["stats"]["alternatives_within_threshold"] > 0


def test_labels_use_move_numbers():
    assert finder.move_label(4, "Bb5") == "3. Bb5"
    assert finder.move_label(5, "a6") == "3... a6"
