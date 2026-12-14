import re

from timelines import page

DATA = {"title": "Test match", "settings": {"max_loss_cp": 30}, "stats": {},
        "games": [{"id": "g1", "label": "Game 1", "white": "A</script><script>alert(1)</script>", "black": "B",
                   "result": "1-0", "start_fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                   "plies": [], "timelines": [], "stats": {}}]}


def test_page_embeds_the_data_safely():
    html = page.render(DATA)
    assert "</script><script>alert(1)" not in html
    assert "Test match" in html


def test_page_loads_nothing_from_other_sites():
    html = page.render(DATA)
    assert not re.search(r"""(src|href)\s*=\s*["']https?://""", html)
