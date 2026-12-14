"""Command line: python -m trainer <command>."""
import argparse
import glob
import json
import os

from . import collector, drill, engine, repertoire, store, tune
from .score import evaluate


def load_config(path="config.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    p = argparse.ArgumentParser(prog="trainer")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("ingest", help="read PGN files"); s.add_argument("files", nargs="+")
    sub.add_parser("tune", help="find the settings that best predict the tuning games (never the locked ones)")
    sub.add_parser("build", help="build the repertoire with the current settings")
    sub.add_parser("score", help="final hit rate on the locked newest games, with the current settings")
    s = sub.add_parser("show", help="print the main lines"); s.add_argument("--color", default="white"); s.add_argument("--limit", type=int, default=15)
    s = sub.add_parser("analyse", help="Stockfish on the main lines"); s.add_argument("--stockfish", required=True); s.add_argument("--color", default="white"); s.add_argument("--depth", type=int, default=18)
    s = sub.add_parser("lessons", help="write verified lessons with Claude (see coach_provider in config.json)"); s.add_argument("--color", default="white"); s.add_argument("--limit", type=int, default=5)
    s = sub.add_parser("drill", help="practise"); s.add_argument("--color", default="white")
    a = p.parse_args(argv)

    cfg = load_config()
    con = store.connect(cfg["db_path"])

    if a.cmd == "ingest":
        files = [f for pattern in a.files for f in glob.glob(pattern)]
        added = 0
        for path in files:
            with open(path, encoding="utf-8", errors="replace") as f:
                added += collector.save_games(con, collector.read_games(f.read(), cfg["player"]))
        print(f"{added} new games for {cfg['player']} from {len(files)} files")

    elif a.cmd == "tune":
        games = collector.load_games(con)
        for color in ("white", "black"):
            best, trials = tune.tune(games, color, cfg["tune_grid"], cfg["tune_games"], cfg["holdout_games"],
                                     "runs/tuning.jsonl")
            print(f"\n{color}: scored on {cfg['tune_games']} tuning games ({cfg['holdout_games']} newest stay locked)")
            print("   half-life  depth  hit rate  coverage")
            for t in trials:
                mark = "  <- best" if t is best else ""
                print(f"  {str(t['half_life_days']):>9}  {t['max_plies']:>5}  {t['hit_rate']:8.1%}  {t['coverage']:8.1%}{mark}")
            store.set_meta(con, f"best_{color}", best)
        print("\nSaved. Run `python -m trainer build` to use them.")

    elif a.cmd == "build":
        games = collector.load_games(con)
        for color in ("white", "black"):
            best = store.get_meta(con, f"best_{color}") or {}
            hl = best.get("half_life_days", cfg["half_life_days"])
            plies = best.get("max_plies", cfg["max_plies"])
            rep = repertoire.build(games, color, max_plies=plies, half_life_days=hl)
            repertoire.save(con, rep)
            n = drill.sync_cards(con, rep, cfg["min_count"])
            print(f"{color}: {len(rep.positions)} positions, {n} drill cards (half-life {hl}, depth {plies})")

    elif a.cmd == "score":
        games = collector.load_games(con)
        for color in ("white", "black"):
            best = store.get_meta(con, f"best_{color}") or {}
            r = evaluate(games, color, cfg["holdout_games"], best.get("max_plies", cfg["max_plies"]),
                         best.get("half_life_days", cfg["half_life_days"]))
            print(f"{color}: hit rate {r['hit_rate']:.1%}, coverage {r['coverage']:.1%}, "
                  f"{r['moves_tested']} moves tested on the {cfg['holdout_games']} locked newest games")

    elif a.cmd == "show":
        rep = repertoire.load(con, a.color)
        for key in rep.ranked()[:a.limit]:
            top = rep.top_move(key)
            line = " ".join(rep.lines.get(key, [])) or "(start)"
            print(f"{line:<40} -> {top.san:<6} x{top.count}  score {top.score_pct()}%  last {top.last_date}")

    elif a.cmd == "analyse":
        rep = repertoire.load(con, a.color)
        eng = engine.open_stockfish(a.stockfish)
        try:
            results = engine.analyse_repertoire(eng, rep, depth=a.depth)
        finally:
            eng.quit()
        for key, r in results.items():
            con.execute("INSERT OR REPLACE INTO analysis VALUES (?, ?, ?)", (a.color, key, json.dumps(r)))
            print(f"{' '.join(rep.lines.get(key, [])) or '(start)':<40} played {r['played_san']:<6} engine {r['engine_best_san']:<6} cost {r['cost_cp']}cp")
        con.commit()

    elif a.cmd == "lessons":
        from .coach import make_writer, write_lesson
        ask = make_writer(cfg)
        rep = repertoire.load(con, a.color)
        games_by_id = {g.id: g for g in collector.load_games(con)}
        kept = 0
        for key in rep.ranked(min_count=2)[:a.limit]:
            row = con.execute("SELECT data FROM analysis WHERE color = ? AND pos_key = ?", (a.color, key)).fetchone()
            lesson, log = write_lesson(ask, rep, key, games_by_id, cfg["player"],
                                       json.loads(row["data"]) if row else None)
            if lesson:
                kept += 1
                con.execute("INSERT OR REPLACE INTO lessons VALUES (?, ?, ?)", (a.color, key, json.dumps(lesson)))
                con.commit()  # keep each lesson even if a usage limit stops the run later
                print(f"OK   {' '.join(rep.lines.get(key, [])) or '(start)'}: {lesson['text']}")
            else:
                print(f"DROP {' '.join(rep.lines.get(key, [])) or '(start)'}: {log[-1]['problems']}")
        con.commit()
        print(f"{kept} lessons passed the verifier")

    elif a.cmd == "drill":
        rep = repertoire.load(con, a.color)
        if not rep.positions:
            raise SystemExit("Nothing to drill yet. Run ingest, tune and build first.")
        session = store.get_meta(con, f"session_{a.color}", 0) + 1
        lessons = {r["pos_key"]: json.loads(r["data"]) for r in con.execute("SELECT * FROM lessons WHERE color = ?", (a.color,))}
        result = drill.run(con, rep, session, lessons)
        store.set_meta(con, f"session_{a.color}", session)
        print(f"\nSession {session}: {result['right']} right, {result['wrong']} to review")
