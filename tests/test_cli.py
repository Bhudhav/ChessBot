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


def test_find_drops_saved_games_that_are_no_longer_in_the_pgn(tmp_path, monkeypatch):
    # A game that was split by a reading bug was saved as a nameless game. Once the PGN reads correctly,
    # that game no longer exists in the file and must not linger in the results.
    from fakes import FakeEngine
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.json").write_text(json.dumps({"out_json": "data/timelines.json", "pgn": "g.pgn", "stockfish": "sf"}))
    (tmp_path / "g.pgn").write_text('[White "A"]\n[Black "B"]\n[Round "1"]\n[Result "*"]\n\n1. e4 e5 2. Nf3 Nc6 *\n\n')
    (tmp_path / "data").mkdir()
    junk = dict(DATA["games"][0], id="junk", label="? vs ?")
    (tmp_path / "data" / "timelines.json").write_text(json.dumps({**DATA, "games": [junk]}))
    monkeypatch.setattr(cli, "open_stockfish", lambda *a, **k: FakeEngine())
    cli.main(["find"])
    saved = json.loads((tmp_path / "data" / "timelines.json").read_text())
    assert [g["label"] for g in saved["games"]] == ["Game 1"]
