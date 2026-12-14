# Opening trainer: project brief for Claude Code

## What this is
A trainer that learns one chess player's openings from their real games and drills them with you.
The player is a setting in `config.json`, so it works for any player.

## The rule that matters most
Code handles the facts. The language model only handles the words.
- Moves, counts, results and dates come from python-chess reading real game files.
- Stockfish scores positions.
- The language model writes lesson text from facts it is given.
- The verifier checks every lesson before anyone sees it: every move legal, every quoted game real, every count matching the data. A lesson that fails goes back to the coach with the reasons, once. If it fails again it is dropped.

## How the pieces fit
`collector` -> `repertoire` -> `engine` -> `coach` -> `verifier` -> `drill`
- `trainer/collector.py`: reads PGN files, keeps the player's games, removes duplicates.
- `trainer/repertoire.py`: a move tree. For each position it stores what the player chose, how often, results, and a recency weight.
- `trainer/score.py`: locks away the player's newest games (`holdout_games` per colour) and measures how often the tree predicts the move they really played. This is the number that must go up, and only `score` may look at those games.
- `trainer/tune.py`: tries settings (recency half-life, depth) on the `tune_games` just before the locked ones and keeps the best. This is the self-improving loop.
- `trainer/engine.py`: Stockfish evaluations of the player's main lines.
- `trainer/coach.py` and `trainer/verifier.py`: lesson writing and checking.
- `trainer/drill.py`: Leitner-box drill. Lines you miss come back sooner.
- `trainer/store.py`: one SQLite file, `data/trainer.db`.

## How we work
Every change goes planner -> tester -> coder -> reviewer, using the agents in `.claude/agents/`.
- The tester writes the failing test first.
- Nothing is merged unless `pytest -q` passes.
- The human reads the reviewer's report and makes the final merge decision.
- Small commits, one task each.

## Commands
- `pip install -r requirements.txt`
- `pytest -q`
- `python -m trainer ingest data/raw/*.pgn`
- `python -m trainer tune`, then `python -m trainer build`
- `python -m trainer score`
- `python -m trainer analyse --stockfish /path/to/stockfish`
- `python -m trainer lessons --limit 5` (runs through Claude Code on the user's Claude plan; set `coach_provider` to `claude` to use `ANTHROPIC_API_KEY` instead)
- `python -m trainer drill --color white`

## Never
- Never invent game data. Test games use fake player names.
- Never commit API keys. Use environment variables.
- Never call the real API or a real engine in tests. Use `tests/fakes.py`.

## Backlog (good first tasks)
1. Filter games by time control, so blitz games don't mix with classical.
2. Accept any move the player chose often, not only the top one, in the drill.
3. Weight moves by results as well as recency, and let the tuner decide how much.
4. A GitHub Actions job that runs the tests on every push, and the collector weekly.
5. A web board for the drill (Flask + chessground), tested end to end with Claude in Chrome.
