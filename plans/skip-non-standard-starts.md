# Skip games that don't start from the normal position

Assumptions: Freestyle (Chess960) games and games set up from a custom FEN have no place in an opening repertoire.

1. Change: `collector.read_games` skips any game whose starting position is not the standard one.
   Files: `trainer/collector.py`.
   Test: `test_chess960_game_is_skipped` (a legal Chess960 game by Test Player is not returned)
   and `test_standard_start_with_fen_header_is_kept` (a normal game that has a FEN header for the normal start is kept).
   Risk: a legal 960 game whose first moves are also legal from the normal start would silently corrupt the tree. The first test uses exactly that kind of game.

Done when: `pytest -q` passes.
