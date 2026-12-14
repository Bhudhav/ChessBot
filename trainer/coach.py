"""Writes short lessons with Claude, then has the verifier check them. One retry with the reasons.
The model only writes words; every fact comes from the repertoire."""
import json
import os
import shutil
import subprocess
import tempfile

import chess

from .verifier import verify_lesson

PROMPT = """You are a chess coach. Write one short lesson about a single position from {player}'s repertoire.
Use ONLY the facts below. Do not mention any game, move or number that is not in them.

Facts (JSON):
{facts}

Reply with JSON only, in this shape:
{{"move_san": "<the move the player chose most>", "times_played": <how many times, from the facts>,
  "games": ["<one to three game ids from the facts>"], "text": "<two to four plain sentences: the idea of the move, and what to remember>"}}
"""


def facts_for(rep, key, games_by_id, analysis=None, max_games=3):
    stats = sorted(rep.positions[key].values(), key=lambda s: (-s.weight, -s.count))
    facts = {
        "line_so_far": " ".join(rep.lines.get(key, [])) or "(starting position)",
        "side_to_move": rep.color,
        "fen": key + " 0 1",
        "choices": [{"move_san": s.san, "times_played": s.count, "score_percent": s.score_pct(),
                     "last_played": s.last_date} for s in stats],
        "example_games": [],
    }
    for gid in stats[0].game_ids[-max_games:]:
        g = games_by_id[gid]
        facts["example_games"].append({"id": gid, "white": g.white, "black": g.black,
                                       "date": g.date.isoformat() if g.date else None, "result": g.result})
    if analysis:
        facts["engine"] = analysis
    return facts


def _parse(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def write_lesson(ask, rep, key, games_by_id, player, analysis=None, max_attempts=2):
    """Ask for a lesson, verify it, and retry once with the problems listed. Returns (lesson or None, log).
    `ask` is any function that takes a prompt and returns the model's text (see make_writer)."""
    facts = facts_for(rep, key, games_by_id, analysis)
    prompt = PROMPT.format(player=player, facts=json.dumps(facts, indent=1))
    log = []
    for attempt in range(1, max_attempts + 1):
        raw = ask(prompt) or ""
        try:
            lesson = _parse(raw)
            problems = verify_lesson(lesson, rep, key, games_by_id)
        except (ValueError, KeyError) as e:
            lesson, problems = None, [f"reply was not valid JSON: {e}"]
        log.append({"attempt": attempt, "problems": problems})
        if not problems:
            return lesson, log
        prompt += "\nYour last answer failed these checks. Fix them and reply with JSON only:\n- " + "\n- ".join(problems)
    return None, log


SYSTEM_PROMPT = "You write short chess lessons from facts you are given. Reply with JSON only."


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
            raise SystemExit(f"Claude Code couldn't write the lesson: {out.get('result', '')}")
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
            raise SystemExit("Lessons use Claude Code, and the `claude` command isn't on your PATH. "
                             "Install it from https://code.claude.com/docs/en/setup and run `claude` once to log in. "
                             "The drill works without it.")
        return claude_code_ask(exe, cfg.get("claude_code_model"))
    if provider == "claude":
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("Set ANTHROPIC_API_KEY to write lessons through the API, or set coach_provider to "
                             "claude-code in config.json to use your Claude plan. The drill works without it.")
        import anthropic
        return claude_api_ask(anthropic.Anthropic(), cfg["claude_model"])
    raise SystemExit(f"Unknown coach_provider {provider!r} in config.json. Use claude-code or claude.")
