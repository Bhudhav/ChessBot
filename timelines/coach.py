"""Claude writes one short note per timeline, for a casual player. The checker reads every note before it is
kept: a move or number that isn't in the facts sends it back once with the reasons, and a second failure drops it.
Stockfish and python-chess supply every fact; Claude only supplies the words."""
import json
import os
import shutil
import subprocess
import tempfile

from .finder import move_label
from .tags import pawns
from .verifier import check_note

PROMPT = """You explain one alternative timeline from a world championship chess game to a casual chess fan.
Use ONLY the facts below. Mention only moves listed in "moves_you_may_mention" and only numbers that appear
in the facts. Do not invent plans, players' thoughts or history.

Facts (JSON):
{facts}

Reply with JSON only: {{"note": "<two or three plain sentences: what changes, and why it is interesting>"}}
"""


def facts_for(game, timeline, max_loss_cp=30):
    """Everything the note may say, and nothing else."""
    real_san = timeline["real_label"].split()[-1]
    return {
        "game": f"{game['label']}: {game['white']} (White) vs {game['black']} (Black), result {game['result']}",
        "real_game_move": timeline["real_label"],
        "timeline_starts_with": timeline["branch_label"],
        "side_that_branches": timeline["mover"],
        "timeline_moves": " ".join(m.get("label") or move_label(m["ply"], m["san"]) for m in timeline["moves"]),
        "how_it_was_checked": f"Stockfish checked every move for both sides: each is within {max_loss_cp / 100:.1f} "
                              "pawns of its best move in that position.",
        "evaluation_at_end_of_timeline": f"{pawns(timeline['end_eval_white'])} (plus is good for White)",
        "evaluation_in_real_game_at_same_point": f"{pawns(timeline['real_eval_white'])}",
        "why_it_is_interesting": [t["text"] for t in timeline["tags"]],
        "moves_you_may_mention": sorted({m["san"] for m in timeline["moves"]} | {real_san}),
    }


def _parse(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def write_note(ask, game, timeline, max_loss_cp=30, max_attempts=2):
    """Ask for a note, check it, and retry once with the problems listed. Returns (note or None, log).
    `ask` is any function that takes a prompt and returns the model's text (see make_writer)."""
    facts = facts_for(game, timeline, max_loss_cp)
    prompt = PROMPT.format(facts=json.dumps(facts, indent=1))
    log = []
    for attempt in range(1, max_attempts + 1):
        raw = ask(prompt) or ""
        try:
            note = str(_parse(raw).get("note", ""))
            problems = check_note(note, facts)
        except (ValueError, AttributeError) as e:
            note, problems = None, [f"reply was not valid JSON: {e}"]
        log.append({"attempt": attempt, "problems": problems})
        if not problems:
            return note, log
        prompt += "\nYour last answer failed these checks. Fix them and reply with JSON only:\n- " + "\n- ".join(problems)
    return None, log


SYSTEM_PROMPT = "You explain chess timelines to casual players, using only facts you are given. Reply with JSON only."


def claude_code_ask(exe, model=None, run=subprocess.run, timeout=300):
    """Wrap the Claude Code CLI as ask(prompt) -> text. Runs on the user's Claude plan login, not API credits.
    No tools, a short system prompt, and a folder outside the repo keep each call small."""
    def ask(prompt):
        cmd = [exe, "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
               "--system-prompt", SYSTEM_PROMPT]
        if model:
            cmd += ["--model", model]
        with tempfile.TemporaryDirectory() as workdir:
            proc = run(cmd, input=prompt, cwd=workdir, capture_output=True, text=True,
                       encoding="utf-8", timeout=timeout)
        try:
            out = json.loads(proc.stdout)
        except ValueError:
            raise SystemExit(f"Claude Code didn't return a result: {(proc.stderr or proc.stdout).strip()[:300]}")
        if proc.returncode != 0 or out.get("is_error"):
            raise SystemExit(f"Claude Code couldn't write the note: {out.get('result', '')}")
        return out.get("result", "")
    return ask


def claude_api_ask(client, model):
    """Wrap an Anthropic API client as ask(prompt) -> text. Needs API credits."""
    def ask(prompt):
        reply = client.messages.create(model=model, max_tokens=600,
                                       messages=[{"role": "user", "content": prompt}])
        return reply.content[0].text
    return ask


def make_writer(cfg):
    """Build ask(prompt) -> text from config.json's coach_provider.
    claude-code: the Claude Code CLI on your Claude plan (default). claude: the API, needs ANTHROPIC_API_KEY."""
    provider = cfg.get("coach_provider", "claude-code")
    if provider == "claude-code":
        exe = shutil.which("claude")
        if not exe:
            raise SystemExit("Notes use Claude Code, and the `claude` command isn't on your PATH. "
                             "Install it from https://code.claude.com/docs/en/setup and run `claude` once to log in. " "The timelines and the page work without notes.")
        return claude_code_ask(exe, cfg.get("claude_code_model"))
    if provider == "claude":
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("Set ANTHROPIC_API_KEY to write notes through the API, or set coach_provider to "
                             "claude-code in config.json to use your Claude plan. The timelines and the page work without notes.")
        import anthropic
        return claude_api_ask(anthropic.Anthropic(), cfg["claude_model"])
    raise SystemExit(f"Unknown coach_provider {provider!r} in config.json. Use claude-code or claude.")
