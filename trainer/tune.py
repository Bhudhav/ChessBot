"""The self-improving loop: try settings, keep the ones that predict held-out games best.

Three slices, oldest to newest: training games, tuning games, locked games.
The tuner only ever sees the first two. `score` uses the locked games for the honest final number."""
import itertools
import json
import os
import time

from .score import evaluate, visible_to_tuner


def tune(games, color, grid, n_tune, n_locked, log_path=None):
    """Try every setting in the grid on the n_tune games just before the locked ones.
    Return the best one and every trial.

    Ties go to the simpler setting: no recency weighting, then the shallower tree.
    """
    visible = visible_to_tuner(games, color, n_locked)
    trials = []
    for half_life, max_plies in itertools.product(grid["half_life_days"], grid["max_plies"]):
        result = evaluate(visible, color, n_tune, max_plies, half_life)
        trials.append({"color": color, "half_life_days": half_life, "max_plies": max_plies, **result})
    simple_first = lambda t: (-t["hit_rate"], t["half_life_days"] is not None, t["max_plies"])
    best = sorted(trials, key=simple_first)[0]
    if log_path:
        os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            for t in trials:
                f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), **t}) + "\n")
    return best, trials
