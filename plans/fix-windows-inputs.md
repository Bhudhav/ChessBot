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
