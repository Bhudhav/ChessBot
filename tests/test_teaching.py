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


class _FakeGenai:
    """Stands in for google.genai.Client. Records the call and returns fixed text."""

    def __init__(self, text):
        self.calls = []
        self.models = SimpleNamespace(generate_content=self._generate)
        self._text = text

    def _generate(self, model, contents, config=None):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self._text)


def test_gemini_ask_sends_prompt_and_returns_text():
    fake = _FakeGenai('{"ok": true}')
    ask = coach.gemini_ask(fake, "gemini-test")
    assert ask("hello") == '{"ok": true}'
    call = fake.calls[0]
    assert call["model"] == "gemini-test" and call["contents"] == "hello"
    assert call["config"]["response_mime_type"] == "application/json"


def test_make_writer_needs_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        coach.make_writer({"coach_provider": "gemini", "gemini_model": "m"})


def test_make_writer_needs_claude_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        coach.make_writer({"coach_provider": "claude", "claude_model": "m"})


def test_make_writer_rejects_unknown_provider():
    with pytest.raises(SystemExit, match="coach_provider"):
        coach.make_writer({"coach_provider": "nope"})
