import chess

from timelines import tags


def board_after(sans, start=None):
    b = chess.Board(start) if start else chess.Board()
    for s in sans.split():
        b.push_san(s)
    return b


def test_material_and_bands():
    assert tags.material(chess.Board(), chess.WHITE) == 39
    assert tags.band(0) == "level" and tags.band(150) == "White is better"
    assert tags.band(-400) == "Black is winning" and tags.band(-120) == "Black is better"


def test_changes_who_is_better():
    assert "White is better" in tags.who_is_better(real_white=0, timeline_white=150, swing_cp=100)
    assert tags.who_is_better(0, 80, 100) is None      # still level
    assert tags.who_is_better(120, 180, 100) is None   # White was already better


def test_sound_sacrifice():
    start = board_after("e4 e5 Nf3 Nc6 Bc4 Nf6")
    boards = [start]
    for s in "Bxf7+ Kxf7 Ng5+".split():
        boards.append(board_after(s, boards[-1].fen()))
    text = tags.sacrifice(boards, chess.WHITE, points=2)
    assert text and "White" in text and "2" in text
    # An ordinary trade is not a sacrifice.
    trade = [board_after("e4 d5")]
    for s in "exd5 Qxd5".split():
        trade.append(board_after(s, trade[-1].fen()))
    assert tags.sacrifice(trade, chess.WHITE, points=2) is None


def test_different_kind_of_game():
    real = board_after("e4 e5 Nf3 Nc6")
    queens_off = board_after("d4 d5 c4 dxc4 Qa4+ Qd7 Qxd7+ Kxd7")
    reasons = tags.kind_of_game(queens_off, real, structure_squares=3)
    assert any("Queens" in r for r in reasons)
    assert tags.kind_of_game(real, real, structure_squares=3) == []


def test_opposite_wing_kings():
    same = chess.Board("2kr4/8/8/8/8/8/8/2KR4 w - - 0 1")
    opposite = chess.Board("2kr4/8/8/8/8/8/8/5RK1 w - - 0 1")
    assert any("opposite" in r for r in tags.kind_of_game(opposite, same, structure_squares=99))
