import argparse
import glob
import json
import os
import shutil
import sys
import time

from . import coach, finder, page, pgn
from .engine import open_stockfish


def load_cfg():
    with open("config.json", encoding="utf-8") as f:
        return json.load(f)


def load_out(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"games": []}


def save_out(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)  # never leave a half-written file behind


def pick(games, which):
    """--games 1,5,10 keeps those rounds; empty keeps all."""
    if not which:
        return games
    wanted = {w.strip() for w in which.split(",") if w.strip()}
    return [g for g in games if (g.round or "").split(".")[0] in wanted]


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m timelines", description="Find the other timelines of a chess match.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("find", help="analyse the games with Stockfish and find the verified timelines")
    s.add_argument("files", nargs="*", help="PGN files (default: pgn in config.json)")
    s.add_argument("--stockfish", help="path to the Stockfish program (default: stockfish in config.json)")
    s.add_argument("--games", help="only these rounds, e.g. 5,10")
    s.add_argument("--quick", action="store_true", help="lower depths for a fast first look")
    s.add_argument("--redo", action="store_true", help="analyse games again even if they are already saved")
    s = sub.add_parser("explain", help="Claude writes a checked note for each timeline")
    s.add_argument("--limit", type=int, default=100)
    s.add_argument("--games", help="only these rounds, e.g. 5,10")
    s = sub.add_parser("page", help="build the web page")
    s.add_argument("--out", help="where to write it (default: out_html in config.json)")
    s = sub.add_parser("show", help="print the timelines in the terminal")
    s.add_argument("--games", help="only these rounds, e.g. 5,10")
    a = p.parse_args(argv)
    cfg = load_cfg()
    out_json = cfg.get("out_json", "data/timelines.json")
    settings = finder.Settings.from_config(cfg)

    if a.cmd == "find":
        if a.quick:
            settings = finder.Settings.from_config({**cfg, "branch_depth": 12, "verify_depth": 10})
        paths = sorted({f for pat in (a.files or [cfg["pgn"]]) for f in glob.glob(pat)})
        if not paths:
            raise SystemExit(f"No PGN files found at {a.files or cfg['pgn']}. Download the match PGN first.")
        all_games = pgn.read_files(paths, cfg.get("player"))
        games = pick(all_games, a.games)
        if not games:
            raise SystemExit("No games to analyse. Check the PGN file and --games.")
        sf = a.stockfish or cfg.get("stockfish")
        if not sf:
            raise SystemExit("Tell me where Stockfish is: --stockfish C:\\path\\to\\stockfish.exe, "
                             "or set \"stockfish\" in config.json.")
        data = load_out(out_json)
        in_pgn = {g.id for g in all_games}
        stale = [g for g in data["games"] if g["id"] not in in_pgn]
        if stale:  # e.g. a half-read game saved before a reading bug was fixed
            print("Dropping saved games that are not in the PGN any more: " + ", ".join(g["label"] for g in stale))
            data["games"] = [g for g in data["games"] if g["id"] in in_pgn]
            save_out(out_json, data)
        done = {g["id"] for g in data["games"]}
        data["settings"] = {k: getattr(settings, k) for k in settings.__dataclass_fields__}
        data["title"], data["short_title"] = cfg.get("title"), cfg.get("short_title")
        engine = open_stockfish(sf, cfg.get("threads"), cfg.get("hash_mb"))
        try:
            for g in games:
                if g.id in done and not a.redo:
                    print(f"{g.label}: already analysed (use --redo to run it again)")
                    continue
                t0 = time.time()

                def progress(i, n, label=g.label):
                    print(f"\r{label}: move {i}/{n}", end="", flush=True)
                report = finder.analyse_game(g, engine, settings, progress)
                st = report["stats"]
                print(f"\r{g.label}: {st['positions']} positions, {st['alternatives_within_threshold']} moves within "
                      f"{settings.max_loss_cp / 100} pawns, {st['candidates_checked']} checked move by move, "
                      f"{len(report['timelines'])} timelines kept ({time.time() - t0:.0f}s)")
                data["games"] = [x for x in data["games"] if x["id"] != g.id] + [report]
                order = {x.id: i for i, x in enumerate(all_games)}
                data["games"].sort(key=lambda x: order.get(x["id"], len(order)))  # keep round order
                save_out(out_json, data)  # saved after every game, so a long run can be stopped and resumed
        finally:
            engine.quit()
        print(f"Saved to {out_json}. Next: python -m timelines page")

    elif a.cmd == "explain":
        data = load_out(out_json)
        ask = coach.make_writer(cfg)
        written = dropped = 0
        for g in data["games"]:
            if a.games and (g.get("round") or "").split(".")[0] not in a.games.split(","):
                continue
            for t in g["timelines"]:
                if t.get("note") or written + dropped >= a.limit:
                    continue
                note, log = coach.write_note(ask, g, t, settings.max_loss_cp)
                if note:
                    t["note"] = note
                    written += 1
                    print(f"OK   {g['label']} {t['branch_label']}: {note}")
                else:
                    dropped += 1
                    print(f"DROP {g['label']} {t['branch_label']}: {log[-1]['problems']}")
                save_out(out_json, data)
        print(f"{written} notes passed the checker, {dropped} dropped")

    elif a.cmd == "page":
        data = load_out(out_json)
        if not data["games"]:
            raise SystemExit("Nothing to show yet. Run `python -m timelines find` first.")
        out = a.out or cfg.get("out_html", "site/index.html")
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(page.render(data))
        print(f"Wrote {out}. Open it in your browser.")
        web_public = cfg.get("web_public", "web/public")
        if os.path.isdir(web_public):  # the Next.js app in web/ reads the same data
            shutil.copyfile(out_json, os.path.join(web_public, "timelines.json"))
            print(f"Copied the data to {web_public}/timelines.json. In web/: npm install, then npm run dev.")

    elif a.cmd == "show":
        data = load_out(out_json)
        for g in data["games"]:
            if a.games and (g.get("round") or "").split(".")[0] not in a.games.split(","):
                continue
            print(f"\n{g['label']}: {g['white']} vs {g['black']} {g['result']}")
            for t in g["timelines"]:
                kinds = ", ".join(x["kind"].replace("_", " ") for x in t["tags"])
                line = " ".join(m["san"] for m in t["moves"])
                print(f"  {t['branch_label']} instead of {t['real_label']}: {line}  [{kinds}]")
            if not g["timelines"]:
                print("  no timeline passed every check")


if __name__ == "__main__":
    sys.exit(main())
