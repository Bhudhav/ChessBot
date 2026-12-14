# Timelines: project brief for Claude Code

## What this is
Replays every game of a chess match and finds the timelines each game could have taken: lines both players could really have played. It builds one web page to explore them.
The match is a setting in `config.json`. Right now it is the 2026 World Championship, Gukesh vs Sindarov.

## The rule that matters most
Code handles the facts. The language model only handles the words.
- python-chess reads the games and checks that every move is legal.
- Stockfish decides what is plausible. Every move in a timeline, for both sides, must be within `max_loss_cp` (30 = 0.3 pawns) of Stockfish's best move in that position, checked on its own. A line stops at the first move that fails. Lines that end up too short are dropped.
- "Interesting" is worked out in code (`timelines/tags.py`): changes who's better, sound sacrifice, different kind of game, only one good move.
- Claude writes one short note per timeline from facts it is given. The checker (`timelines/verifier.py`) rejects any move or number that isn't in the facts. A failed note goes back once with the reasons. If it fails again it is dropped.

## How the pieces fit
`pgn` -> `finder` (uses `engine` and `tags`) -> `coach` + `verifier` -> `page`
- `timelines/pgn.py`: reads PGN files. Skips broken games, Chess960 and set-up positions, and duplicates.
- `timelines/engine.py`: a thin layer over Stockfish. Scores are centipawns for the side to move.
- `timelines/finder.py`: stage 1 ranks the moves in every real position and turns each move within `max_loss_cp` of the best (other than the one played) into a candidate. Stage 2 checks every move of the most promising candidates on its own.
- `timelines/tags.py`: the four reasons a timeline is interesting, from boards and scores only.
- `timelines/coach.py` and `timelines/verifier.py`: note writing and checking. Notes run through Claude Code on the user's Claude plan by default.
- `timelines/page.py`: one self-contained HTML page. Nothing loaded from other sites.
- `timelines/cli.py`: `find`, `show`, `explain`, `page`.
- `web/`: a Next.js static app (first version from v0) that reads `web/public/timelines.json`. `page` copies the data there. The same honesty rules apply: it shows only what is in the data.
Results go to `data/timelines.json`, saved after every game so a long run can stop and resume. The page goes to `site/index.html`.

## How we work
Every change goes planner -> tester -> coder -> reviewer, using the agents in `.claude/agents/`.
- The tester writes the failing test first.
- Nothing is merged unless `pytest -q` passes.
- The human reads the reviewer's report and makes the final merge decision.
- Small commits, one task each.
- Never loosen `max_loss_cp` or skip a check in `finder.verify` to get more timelines. If a change touches them, the plan must say the human asked for it.

## Commands
- `pip install -r requirements.txt`
- `pytest -q`
- `python -m timelines find --stockfish /path/to/stockfish` (add `--quick` for a fast first look, `--games 10` for one game)
- `python -m timelines show`
- `python -m timelines explain --limit 10` (Claude Code on the user's Claude plan; set `coach_provider` to `claude` to use `ANTHROPIC_API_KEY` instead)
- `python -m timelines page`

## Never
- Never invent game data. Test games use fake player names.
- Never commit API keys. Use environment variables.
- Never call the real API or a real engine in tests. Use `tests/fakes.py`.
- Never let the language model produce a move, an evaluation or a tag.

## Backlog (good first tasks)
1. On the page, draw Stockfish's best move as an arrow when the real move lost more than 0.3 pawns. (Store the best move's UCI in each ply first.)
2. Let the page filter timelines by tag.
3. Print an estimated run time before `find` starts, from the number of moves and the depths.
4. Merge timelines that reach the same position by different move orders.
5. Test the page end to end with Claude in Chrome: pick a game, walk a timeline, check the board matches the moves.

The old opening trainer is kept on the `archive/opening-trainer-v1` branch.
