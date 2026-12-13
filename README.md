# ChessBot: opening trainer

Learns one chess player's openings from their real games, checks itself against games it hasn't seen, and drills you on them.

## Quick start
```
pip install -r requirements.txt
pytest -q                                   # 25 tests, no network needed
```
1. Download game files (PGN). Lichess broadcast pages let you download every game from an event as one file. Put them in `data/raw/`.
2. Set `"player"` in `config.json` to part of the player's name as it appears in the files, for example `"Gukesh"`.
3. Run:
```
python -m trainer ingest "data/raw/*.pgn"
python -m trainer tune        # finds the settings that best predict games it hasn't seen
python -m trainer build
python -m trainer show --color white
python -m trainer drill --color white
```
Optional:
```
python -m trainer analyse --stockfish /path/to/stockfish --color white
python -m trainer lessons --color white --limit 5
```
Lessons run through Claude Code on your Claude plan (Pro or higher), so no API key is needed.
Install Claude Code and run `claude` once to log in. Each lesson uses some of your plan's usage,
so start with a small `--limit`. If you hit the limit, the lessons already written are kept.
To use the API instead, set `"coach_provider": "claude"` in `config.json` and set `ANTHROPIC_API_KEY`.
The verifier checks every lesson the same way either way.

## How it improves itself
`tune` holds back the player's newest games, builds the tree from the rest, and measures how often the tree's top move is the move the player really chose. It tries different recency half-lives and depths and keeps the best. Every trial is logged in `runs/tuning.jsonl`, so you can see the score change as new games arrive.

On the made-up test games the score goes from 75% with no recency weighting to 100% with it, because the made-up player switched from 1.d4 to 1.e4. Real games will score lower. That's the number to push up.

## Why the language model can't make things up
The coach only gets facts from the database. Every lesson goes through `trainer/verifier.py`: the move must be one the player chose, the count must match, every cited game must exist and reach that position, and every move named in the text must be legal there. A failed lesson goes back once with the reasons, then gets dropped.

## Building it further with Claude Code
`CLAUDE.md` is the project brief. `.claude/agents/` has four agents: planner, tester, coder, reviewer. The backlog in `CLAUDE.md` lists good first tasks.
