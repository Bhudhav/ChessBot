# Write lessons on the user's Claude Pro plan, through Claude Code

Assumptions: the user has Claude Pro, no API credits, and doesn't want Gemini.
Claude Code's print mode (`claude -p`) runs on the Pro login, so lessons can use it.
Costs Pro usage, so each call is kept small: Sonnet, a short system prompt, no tools,
run outside the repo so the project's CLAUDE.md isn't loaded.

1. Change: `coach.write_lesson` takes a plain function `ask(prompt) -> text`.
   Files: `trainer/coach.py`, `tests/fakes.py`, `tests/test_teaching.py`.
   Test: existing lesson tests pass with the new signature.
2. Change: `coach.claude_code_ask(exe, model, run)` calls `claude -p --output-format json --tools ""`,
   sends the prompt on stdin, returns `result`, and stops with the CLI's own message on an error
   (not signed in, usage limit reached).
   Tests: `test_claude_code_ask_runs_print_mode_without_tools`, `test_claude_code_ask_stops_on_error`.
3. Change: `coach.make_writer(cfg)` picks `claude-code` (default) or `claude` (API key) from `coach_provider`.
   Tests: `test_make_writer_needs_claude_code_installed`, `test_make_writer_needs_claude_key`,
   `test_make_writer_rejects_unknown_provider`.
4. Change: the `lessons` command commits after each lesson, so hitting the Pro limit mid-run keeps
   the lessons already written.
   Files: `trainer/cli.py`, `config.json`, README, CLAUDE.md.

Done when: `pytest -q` passes and no test runs the real `claude` command.
