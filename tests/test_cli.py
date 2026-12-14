import json

from timelines import cli

DATA = {"title": "T", "settings": {"max_loss_cp": 30, "branch_depth": 18, "verify_depth": 16},
        "games": [{"id": "g1", "label": "Game 1", "white": "A", "black": "B", "result": "1-0", "date": None,
                   "round": "1", "start_fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                   "final_eval_white": 0, "plies": [], "timelines": [], "stats": {}}]}


def test_page_also_feeds_the_web_app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.json").write_text(json.dumps({"out_json": "data/timelines.json", "out_html": "site/index.html"}))
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "timelines.json").write_text(json.dumps(DATA))
    (tmp_path / "web" / "public").mkdir(parents=True)
    cli.main(["page"])
    assert (tmp_path / "site" / "index.html").exists()
    assert json.loads((tmp_path / "web" / "public" / "timelines.json").read_text()) == DATA
