# Pivot: Timelines for Gukesh vs Sindarov (World Championship 2026)

Decisions the human made:
- Archive the opening trainer (branch `archive/opening-trainer-v1`); main becomes Timelines.
- A move counts as plausible only within 0.3 pawns of Stockfish's best move.
- Every move of every timeline, for both sides, is checked by Stockfish on its own.
- Interesting = changes who's better, sound sacrifice, different kind of game, only one good move (all four).
- Output: a shareable web page.

Tasks:
1. `pgn.read_games` reads every standard game once, with round and result. Tests: `tests/test_pgn.py`.
2. `tags`: the four reasons, from boards and scores. Tests: `tests/test_tags.py`.
3. `finder.analyse_game`: stage 1 candidates within the threshold, stage 2 move-by-move check.
   Tests: `test_alternatives_must_be_within_threshold`, `test_every_move_in_a_timeline_is_checked_by_the_engine`,
   `test_the_real_move_is_never_offered_as_a_timeline`, `test_only_move_in_the_real_game_is_marked`.
4. `coach.write_note` + `verifier.check_note`: Claude's note, rejected if it names a move or number not in the facts.
   Tests: `tests/test_notes.py`.
5. `page.render`: self-contained HTML, data embedded safely. Tests: `tests/test_page.py`.

Done when: `pytest -q` passes.
