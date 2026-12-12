"""Writes short lessons with the Claude API, then has the verifier check them. One retry with the reasons."""
import json
import os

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


def write_lesson(client, rep, key, games_by_id, player, model, analysis=None, max_attempts=2):
    """Ask for a lesson, verify it, and retry once with the problems listed. Returns (lesson or None, log)."""
    facts = facts_for(rep, key, games_by_id, analysis)
    prompt = PROMPT.format(player=player, facts=json.dumps(facts, indent=1))
    log = []
    for attempt in range(1, max_attempts + 1):
        reply = client.messages.create(model=model, max_tokens=600,
                                       messages=[{"role": "user", "content": prompt}])
        raw = reply.content[0].text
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


def make_client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("Set ANTHROPIC_API_KEY to write lessons. The drill works without it.")
    import anthropic
    return anthropic.Anthropic()
