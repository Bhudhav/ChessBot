# Read Windows-made PGNs correctly, and accept the Stockfish folder

Found on the user's PC:
- Game 1's PGN came out with doubled line endings (\r\r\n). Python reads that as a blank line between
  the headers and the moves, so Game 1 split into a header-only game and a nameless game.
- `--stockfish` pointed at the unzipped Stockfish folder, and Windows says "Access is denied" when asked
  to run a folder.

1. Change: `pgn.read_files` reads bytes, drops a BOM and turns \r\r\n, \r\n and \r into \n before parsing.
   Test: `test_doubled_windows_line_endings_still_read_as_one_game`.
2. Change: `engine.resolve_stockfish` accepts the program or the folder it came in (searching inside),
   and stops with a plain message when neither works.
   Tests: `test_folder_resolves_to_the_stockfish_program`, `test_missing_stockfish_says_what_to_do`.
3. `.gitignore`: keep the Stockfish folder, .exe and .zip files out of the repo.

Done when: `pytest -q` passes.

## Follow-up: the real cause of the Game 1 split
Checked against the user's actual file: line endings were fine. Game 1's broadcast PGN has two blank lines
between its headers and its moves, and a PGN reader treats the second as the end of the game.
1. `pgn.clean_text` squeezes every run of blank lines into one.
   Test: `test_extra_blank_lines_after_the_headers_keep_the_game_whole`.
2. `find` drops saved games that are no longer in the PGN (the nameless half of Game 1), and keeps the
   saved games in round order. Test: `test_find_drops_saved_games_that_are_no_longer_in_the_pgn`.
