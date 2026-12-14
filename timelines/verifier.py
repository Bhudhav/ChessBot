"""Checks Claude's note against the facts before anyone sees it. Code checks facts; the model's words get no trust."""
import json
import re

# A chess move written the usual way: Nf3, exd5, O-O, e8=Q+ ...
SAN_TOKEN = re.compile(r"(?<![\w-])(O-O-O|O-O|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?)(?![\w-])")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
MAX_WORDS = 80


def check_note(note, facts):
    """Return a list of problems. An empty list means the note passed."""
    note = (note or "").strip()
    if not note:
        return ["the note is empty"]
    problems = []
    allowed_moves = {m.rstrip("+#") for m in facts["moves_you_may_mention"]}
    for token in SAN_TOKEN.findall(note):
        if token.rstrip("+#") not in allowed_moves:
            problems.append(f"the note mentions {token}, which is not in this timeline or the real move")
    allowed_numbers = set(NUMBER.findall(json.dumps(facts)))
    for num in NUMBER.findall(note):
        if num not in allowed_numbers:
            problems.append(f"the note says {num}, which is not a number in the facts")
    if len(note.split()) > MAX_WORDS:
        problems.append(f"the note is longer than {MAX_WORDS} words")
    return problems
