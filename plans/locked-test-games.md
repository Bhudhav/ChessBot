# Keep the newest games locked away from the tuner

Problem: `tune` picks settings by scoring them on the newest held-out games, and `score` then reports
on those same games. The reported hit rate is flattering, and an agent told to push it up would just
fit those few games.

Assumptions: the newest `holdout_games` per colour are locked and only `score` sees them. The tuner
scores settings on the `tune_games` just before them. Both are counts per colour, set to 100 each for
a real player's games (the old 10 was sized for the 40-game test file).

1. Change: `tune.tune(games, color, grid, n_tune, n_locked)` drops the locked games before it scores anything.
   Files: `trainer/tune.py`, `trainer/score.py`, `trainer/cli.py`, `config.json`.
   Test: `test_tuning_never_sees_the_locked_games`. The existing tuner test moves to the new signature.
2. Change: the reviewer agent flags any change to the split, `score.py` or these two settings.
   Files: `.claude/agents/reviewer.md`.

Done when: `pytest -q` passes.
