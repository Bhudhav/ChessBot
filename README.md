# Timelines: Gukesh vs Sindarov, 2026

What else could each game of the 2026 World Championship have become?

This tool replays every game and finds the other timelines: lines both players could really have played. Stockfish checks every move of every timeline, for both sides. Each move must be within 0.3 pawns of Stockfish's best move in that position, or the line stops there. The result is one web page where you pick a game, step through it, and walk the timelines next to the real game.

## Run it

1. **Get Stockfish.** Download it for your computer from stockfishchess.org. On Windows, unzip it and note where `stockfish.exe` is.
2. **Get the games.** Download the match PGN (for example "Download all games" on the Lichess broadcast) and save it as `data/raw/wcc2026.pgn`.
3. **Run a quick first look at one game:**
   ```
   pip install -r requirements.txt
   pytest -q
   python -m timelines find --stockfish C:\path\to\stockfish.exe --games 10 --quick
   python -m timelines page
   ```
   Open `site/index.html` in your browser.
4. **Run the full match.** Drop `--quick` and `--games`. It saves after every game, so you can stop it and run the same command again to carry on. The full run takes a while, depending on your computer. `threads` in `config.json` lets Stockfish use more CPU cores.
5. **Optional: Claude's notes.** `python -m timelines explain --limit 10`, then `python -m timelines page` again. This uses Claude Code on your Claude plan. Run `claude` once first to log in.

`python -m timelines show` prints the timelines in the terminal.

## The web app (web/)

`web/` is a Next.js app that shows the same data with a richer interface. `python -m timelines page` copies `data/timelines.json` into `web/public/` for it. To run it you need Node.js (on Windows: `winget install OpenJS.NodeJS.LTS`), then:
```
cd web
npm install
npm run dev
```
Open http://localhost:3000. `npm run build` writes a static site to `web/out/` that any static host (Vercel, GitHub Pages) can serve.

## How it decides

**Plausible.** In each real position, Stockfish ranks its top moves. Any move within 0.3 pawns of the best one, other than the move that was played, starts a candidate timeline, using Stockfish's own continuation. The first 5 moves are skipped as opening preparation.

**Checked.** The most promising candidates are replayed move by move. Every move, for both sides, is checked again on its own: it must be within 0.3 pawns of Stockfish's best move in that position. The line stops at the first move that fails. Lines shorter than 6 plies are dropped.

**Interesting.** A timeline needs at least one of these, all worked out in code:
- **Changes who's better:** it ends with a different side better than the real game at the same point, by at least a pawn.
- **Sound sacrifice:** the side that branched ends down at least the exchange, and Stockfish still rates every move fine.
- **Different kind of game:** queens come off (or stay on), the kings end up on opposite wings, or at least 3 pawns stand on other squares.
- **Only one good move:** somewhere in the line, every other move was at least 1.5 pawns worse.

All of these numbers are settings in `config.json`.

## Where the AI fits

Language models are not reliable at calculating chess, so Claude does none of the chess here.
- python-chess reads the games and checks that every move is legal.
- Stockfish finds and checks every timeline.
- Code decides what counts as interesting.
- Claude writes a short note for each timeline from the facts it is given. A checker rejects any note that names a move or a number that isn't in those facts. A note gets one retry, then it is dropped.

The code was built with Claude Code agents: a planner, a tester who writes the failing test first, a coder and a reviewer. A human makes every merge decision.

Engine scores at a fixed depth can change with a deeper search. Treat them as strong estimates, not proof.

The earlier opening trainer is kept on the `archive/opening-trainer-v1` branch.
