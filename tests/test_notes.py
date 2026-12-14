from fakes import FakeClient
from timelines import coach, verifier

GAME = {"label": "Game 1", "white": "W Player", "black": "B Player", "result": "1/2-1/2"}
TIMELINE = {
    "branch_ply": 4, "branch_label": "3. Bc4", "real_label": "3. Bb5", "mover": "White",
    "moves": [{"san": "Bc4", "ply": 4}, {"san": "Nf6", "ply": 5}, {"san": "d3", "ply": 6}, {"san": "Bc5", "ply": 7}],
    "end_eval_white": 150, "real_eval_white": 0,
    "tags": [{"kind": "changes_who_is_better", "text": "Real game: level. This timeline: White is better (+1.5)."}],
}


def facts():
    return coach.facts_for(GAME, TIMELINE)


def test_checker_accepts_a_note_built_from_the_facts():
    note = "Instead of 3. Bb5, White plays 3. Bc4. After Nf6 and d3, Stockfish rates White better by 1.5 pawns."
    assert verifier.check_note(note, facts()) == []


def test_checker_rejects_a_move_outside_the_timeline():
    problems = verifier.check_note("White plays Bc4 and then Ng5 wins.", facts())
    assert any("Ng5" in p for p in problems)


def test_checker_rejects_a_number_not_in_the_facts():
    problems = verifier.check_note("White plays Bc4 and is better by 2.7 pawns.", facts())
    assert any("2.7" in p for p in problems)


def test_checker_rejects_an_empty_note():
    assert verifier.check_note("  ", facts())


def test_coach_retries_once_with_the_problems_then_succeeds():
    good = {"note": "White plays Bc4 instead of Bb5, and Stockfish rates it better by 1.5 pawns."}
    client = FakeClient([{"note": "Bc4 and then Ng5 wins."}, good])
    note, log = coach.write_note(client, GAME, TIMELINE)
    assert note == good["note"] and len(log) == 2
    assert "Ng5" in client.prompts[1]


def test_coach_drops_a_note_that_fails_twice():
    client = FakeClient([{"note": "Ng5 wins."}, {"note": "Qh5 wins."}])
    note, log = coach.write_note(client, GAME, TIMELINE)
    assert note is None and len(log) == 2
