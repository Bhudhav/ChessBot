# Write lessons with a free Gemini key, keep Claude as an option

Assumptions: the user has no Anthropic API credits. Gemini's free tier covers short lessons.
The verifier stays exactly as it is, so a weaker or different model can't get a wrong fact past it.

1. Change: `coach.write_lesson` takes a plain function `ask(prompt) -> text` instead of an Anthropic client.
   Files: `trainer/coach.py`, `tests/fakes.py`, `tests/test_teaching.py`.
   Test: existing lesson tests pass with the new signature.
2. Change: `coach.gemini_ask(client, model)` wraps a google-genai client and asks for JSON.
   Test: `test_gemini_ask_sends_prompt_and_returns_text` (fake client, no network).
3. Change: `coach.make_writer(cfg)` picks Gemini or Claude from `coach_provider` in config.json and
   stops with a clear message when the key is missing or the provider is unknown.
   Files: `trainer/coach.py`, `trainer/cli.py`, `config.json`, `requirements.txt`, README, CLAUDE.md.
   Tests: `test_make_writer_needs_gemini_key`, `test_make_writer_needs_claude_key`, `test_make_writer_rejects_unknown_provider`.

Done when: `pytest -q` passes and no test touches the network.
