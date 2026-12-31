import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("run_metagpt", Path(__file__).resolve().parents[1] / "scripts" / "run_metagpt.py")


def test_generated_files_keep_carriage_returns(tmp_path):
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ws = tmp_path / "ws"
    (ws / "pkg").mkdir(parents=True)
    code = b'def f():\n    s = "a\rb"\n    return s\n'
    (ws / "pkg" / "m.py").write_bytes(code)
    got = mod.generated_files(ws)
    assert got["pkg/m.py"] == code.decode()
