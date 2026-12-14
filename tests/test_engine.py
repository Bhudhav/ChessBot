import pytest

from timelines import engine


def test_folder_resolves_to_the_stockfish_program(tmp_path):
    # The Windows download unzips to a folder, sometimes with another folder inside it.
    inner = tmp_path / "stockfish" / "stockfish"
    inner.mkdir(parents=True)
    exe = inner / "stockfish-windows-x86-64-avx2.exe"
    exe.write_bytes(b"")
    (inner / "Readme.md").write_text("not the program")
    assert engine.resolve_stockfish(str(tmp_path / "stockfish")) == str(exe)
    assert engine.resolve_stockfish(str(exe)) == str(exe)


def test_missing_stockfish_says_what_to_do(tmp_path):
    with pytest.raises(SystemExit, match="Stockfish"):
        engine.resolve_stockfish(str(tmp_path / "nowhere"))
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(SystemExit, match="no Stockfish program"):
        engine.resolve_stockfish(str(empty))
