import json
import os
from types import SimpleNamespace

import chess
import pytest

from fakes import FakeClient, FakeEngine
from trainer import coach, drill, engine, repertoire
from trainer.repertoire import pos_key
from trainer.verifier import verify_lesson


def after(*sans):
    b = chess.Board()
    for s in sans:
        b.push_san(s)
    return pos_key(b)


# ---------- engine analyst ----------

def test_engine_marks_cost_when_player_misses_the_best_move():
    board = chess.Board()
    fake = FakeEngine({"d2d4": 40, "e2e4": 30})
    r = engine.analyse_position(fake, board, "e2e4", multipv=3)
    assert r["engine_best_san"] == "d4" and r["played_san"] == "e4" and r["cost_cp"] == 10


def test_engine_scores_a_move_outside_its_top_lines():
    board = chess.Board()
    # After 1.a3 it's Black's turn, and Black's best reply (e7e5) scores +70 for Black.
    fake = FakeEngine({"d2d4": 40, "e2e4": 30, "c2c4": 20, "e7e5": 70}, default=-80)
    r = engine.analyse_position(fake, board, "a2a3", multipv=3)
    assert r["played_san"] == "a3" and r["cost_cp"] > 0


def test_analyse_repertoire_covers_main_positions(white_rep):
    out = engine.analyse_repertoire(FakeEngine({}), white_rep, limit=3, min_count=2)
    assert len(out) == 3 and all("cost_cp" in r for r in out.values())


# ---------- verifier ----------

def lesson(**kw):
    base = {"move_san": "Nf3", "times_played": 4, "games": [], "text": "Nf3 develops and attacks e5."}
    base.update(kw)
    return base


def test_true_lesson_passes(white_rep, games):
    key = after("e4", "e5")
    stat = white_rep.top_move(key)
    ok = lesson(times_played=stat.count, games=stat.game_ids[:2])
    assert verify_lesson(ok, white_rep, key, {g.id: g for g in games}) == []


def test_lesson_with_wrong_count_fails(white_rep, games):
    key = after("e4", "e5")
    stat = white_rep.top_move(key)
    bad = lesson(times_played=stat.count + 3, games=stat.game_ids[:1])
    assert any("times_played" in p for p in verify_lesson(bad, white_rep, key, {g.id: g for g in games}))


def test_lesson_citing_a_made_up_game_fails(white_rep, games):
    key = after("e4", "e5")
    stat = white_rep.top_move(key)
    bad = lesson(times_played=stat.count, games=["fakegame01"])
    assert any("does not exist" in p for p in verify_lesson(bad, white_rep, key, {g.id: g for g in games}))


def test_lesson_mentioning_an_impossible_move_fails(white_rep, games):
    key = after("e4", "e5")
    stat = white_rep.top_move(key)
    bad = lesson(times_played=stat.count, games=stat.game_ids[:1], text="Nf3 and later Qh7 wins.")
    problems = verify_lesson(bad, white_rep, key, {g.id: g for g in games})
    assert any("Qh7" in p for p in problems)


def test_lesson_for_a_move_the_player_never_chose_fails(white_rep, games):
    key = after("e4", "e5")
    bad = lesson(move_san="Bc4", times_played=1, games=[])
    problems = verify_lesson(bad, white_rep, key, {g.id: g for g in games})
    assert any("not a move the player chose" in p for p in problems)


# ---------- coach: verify, then retry once with the reasons ----------

def test_coach_retries_with_problems_then_succeeds(white_rep, games):
    key = after("e4", "e5")
    stat = white_rep.top_move(key)
    wrong = {"move_san": "Nf3", "times_played": 99, "games": stat.game_ids[:1], "text": "Nf3 is standard."}
    right = {"move_san": "Nf3", "times_played": stat.count, "games": stat.game_ids[:1], "text": "Nf3 hits e5."}
    client = FakeClient([wrong, right])
    result, log = coach.write_lesson(client, white_rep, key, {g.id: g for g in games}, "Test Player")
    assert result == right and len(log) == 2
    assert "times_played is 99" in client.prompts[1]


def test_coach_drops_a_lesson_that_fails_twice(white_rep, games):
    key = after("e4", "e5")
    client = FakeClient(["not json at all", {"move_san": "Qh5", "times_played": 1, "games": [], "text": "x"}])
    result, log = coach.write_lesson(client, white_rep, key, {g.id: g for g in games}, "Test Player")
    assert result is None and len(log) == 2


def test_coach_prompt_only_contains_real_facts(white_rep, games):
    key = after("e4", "e5")
    facts = coach.facts_for(white_rep, key, {g.id: g for g in games})
    assert facts["line_so_far"] == "e4 e5"
    assert {c["move_san"] for c in facts["choices"]} == {s.san for s in white_rep.positions[key].values()}


# ---------- drill ----------

def test_right_answer_moves_card_up_and_wrong_resets(con, white_rep):
    drill.sync_cards(con, white_rep)
    key = pos_key(chess.Board())
    assert drill.check_answer(white_rep, key, "e4") == (True, "e4")
    assert drill.record(con, "white", key, True, session=1) == 2
    assert drill.record(con, "white", key, False, session=2) == 1


def test_bad_input_is_just_wrong(white_rep):
    assert drill.check_answer(white_rep, pos_key(chess.Board()), "banana")[0] is False


def test_interactive_session_with_scripted_answers(con, white_rep):
    drill.sync_cards(con, white_rep)
    answers = iter(["e4", "a3", "q"])
    lines = []
    result = drill.run(con, white_rep, session=1, ask=lambda _: next(answers), say=lines.append, limit=5)
    assert result == {"right": 1, "wrong": 1}
    assert any("The main move is" in l for l in lines)
    assert len(drill.due_cards(con, "white", session=1)) >= 1  # the missed card is due again


class _FakeRun:
    """Stands in for subprocess.run. Records the call and returns what `claude -p --output-format json` prints."""

    def __init__(self, result, is_error=False, returncode=0):
        self.calls = []
        self.out = json.dumps({"type": "result", "is_error": is_error, "result": result})
        self.returncode = returncode

    def __call__(self, cmd, **kw):
        self.calls.append({"cmd": cmd, **kw})
        return SimpleNamespace(returncode=self.returncode, stdout=self.out, stderr="")


def test_claude_code_ask_runs_print_mode_without_tools():
    run = _FakeRun('{"ok": true}')
    ask = coach.claude_code_ask("claude", "sonnet", run=run)
    assert ask("the prompt") == '{"ok": true}'
    call = run.calls[0]
    cmd = call["cmd"]
    assert cmd[0] == "claude" and "-p" in cmd
    assert cmd[cmd.index("--tools") + 1] == ""                 # no file or shell access
    assert cmd[cmd.index("--output-format") + 1] == "json"
    assert cmd[cmd.index("--model") + 1] == "sonnet"
    assert "--system-prompt" in cmd                            # short prompt instead of the coding one
    assert call["input"] == "the prompt"                       # prompt goes on stdin, not the command line
    assert os.path.realpath(call["cwd"]) != os.path.realpath(os.getcwd())  # outside the repo


def test_claude_code_ask_stops_on_error():
    run = _FakeRun("You've hit your usage limit", is_error=True)
    ask = coach.claude_code_ask("claude", None, run=run)
    with pytest.raises(SystemExit, match="usage limit"):
        ask("the prompt")
    assert "--model" not in run.calls[0]["cmd"]                # no model set means Claude Code's default


def test_make_writer_needs_claude_code_installed(monkeypatch):
    monkeypatch.setattr(coach.shutil, "which", lambda name: None)
    with pytest.raises(SystemExit, match="Claude Code"):
        coach.make_writer({"coach_provider": "claude-code"})


def test_make_writer_needs_claude_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        coach.make_writer({"coach_provider": "claude", "claude_model": "m"})


def test_make_writer_rejects_unknown_provider():
    with pytest.raises(SystemExit, match="coach_provider"):
        coach.make_writer({"coach_provider": "nope"})
