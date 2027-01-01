"""Experiment 7's analysis, fed Experiment 3's own runs, must reproduce the registered Experiment 3 result."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_exp7_analysis_reproduces_exp3(tmp_path):
    shutil.copy(ROOT / "results/experiment_7/exp7_selected.json", tmp_path)
    for f in (ROOT / "results/experiment_3").glob("level*.json"):
        d = json.loads(f.read_text())
        keep = [r for r in d["rows"] if r["condition"] in ("G2", "Hp", "G7")]
        keep += [dict(r, condition="H2") for r in d["rows"] if r["condition"] == "G7"]
        d["rows"] = keep
        (tmp_path / f.name).write_text(json.dumps(d))
    subprocess.run([sys.executable, str(ROOT / "scripts/analyse_exp7.py"), "--results", str(tmp_path)],
                   check=True, capture_output=True)
    s = json.loads((tmp_path / "summary.json").read_text())
    r1 = s["R1_single_G2_minus_Hp"]
    assert r1["projects"] == 14 and round(r1["mean_pass_diff"], 3) == 0.136
    assert r1["sign_flip_p_one_sided"] == 0.0059 and r1["replicated_p_lt_0_05"]
    assert s["R4_cross_model"]["same_sign"] == 20
