"""Per-project test environment for RealBench (plan amendment v1.14).

Experiment 3 under plan v1.13 used one shared test environment, so the reference code of 25 of 34
candidates failed to import its own dependencies. Here every project gets its own virtual environment
on top of the shared base (system site packages: pytest, torch CPU and scripts/realbench_test_requirements.txt),
with the project's declared third-party dependencies installed. The project itself is never installed:
the tests must import the code that the agents write. The registered check that empty code passes no
test also catches any installed package that would shadow the project's own modules.

  python scripts/project_env.py <project dir> <venv dir> [--freeze-out f.txt | --freeze-in f.txt]

Prints the venv's python path on the last line. Writes <venv>/env_report.json.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

CONSTRAINTS = Path(__file__).resolve().parent / "realbench_test_requirements.txt"
SKIP = re.compile(r"^\s*(-e\b|--editable|\.|file:|/|\.\.?/)|^\s*-r\s|^\s*--?(index|extra-index|find-links|trusted-host)")



def read_text_any(f):
    """Read a text file whatever its encoding (some projects ship UTF-16 requirements files)."""
    b = f.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in b[:200]:
        for enc in ("utf-16", "utf-16-le", "utf-16-be"):
            try:
                t = b.decode(enc)
                if "\x00" not in t:
                    return t
            except UnicodeDecodeError:
                pass
    return b.decode("utf-8", errors="ignore").replace("\x00", "")

def _clean(reqs: list[str], own_names: set[str]) -> list[str]:
    out = []
    for r in reqs:
        r = r.split("#", 1)[0].strip()
        if not r or SKIP.search(r):
            continue
        name = re.split(r"[\s<>=!~;\[@]", r, 1)[0].lower().replace("_", "-")
        if name in own_names:                       # never install the project itself
            continue
        out.append(r)
    return sorted(set(out))


IMPORT_TO_DIST = {"bs4": "beautifulsoup4", "yaml": "pyyaml", "cv2": "opencv-python-headless", "PIL": "pillow",
                  "sklearn": "scikit-learn", "dotenv": "python-dotenv", "dateutil": "python-dateutil",
                  "jwt": "pyjwt", "Crypto": "pycryptodome", "magic": "python-magic", "docx": "python-docx",
                  "pptx": "python-pptx", "telegram": "python-telegram-bot", "git": "gitpython", "serial": "pyserial",
                  "OpenSSL": "pyopenssl", "attr": "attrs", "google": "protobuf", "fitz": "pymupdf",
                  "skimage": "scikit-image", "Levenshtein": "python-levenshtein", "dns": "dnspython",
                  "nmap": "python-nmap", "whois": "python-whois", "speedtest": "speedtest-cli",
                  "mpl_toolkits": "matplotlib", "pkg_resources": "setuptools", "multipart": "python-multipart"}


def imported_packages(project: Path) -> list[str]:
    """Third-party top-level imports of the reference code and tests (fallback when nothing is declared)."""
    root = project / "proj_with_test"
    local = {p.stem for p in root.rglob("*.py")} | {p.name for p in root.rglob("*") if p.is_dir()}
    names = set()
    for f in root.rglob("*.py"):
        try:
            tree = ast.parse(read_text_any(f))
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                names.add(n.module.split(".")[0])
    third = sorted(x for x in names if x and x not in sys.stdlib_module_names and x not in local and not x.startswith("_"))
    return [(x, IMPORT_TO_DIST.get(x, x)) for x in third if x not in ("pytest", "_pytest")]


def declared_dependencies(project: Path) -> tuple[list[str], list[str]]:
    """Third-party requirements declared by the project, and the files they came from (imports are
    handled separately in build(), installed only when the base environment cannot import them)."""
    root = project / "proj_with_test"
    own = {project.name.lower().replace("_", "-"), project.name.split("_", 1)[-1].lower().replace("_", "-")}
    reqs, sources = [], []
    for f in sorted(root.rglob("requirements*.txt")):
        if any(p in f.parts for p in ("tests", "test", "docs", "node_modules", ".venv")):
            continue
        if "dev" in f.name or "test" in f.name or "doc" in f.name:
            continue
        reqs += read_text_any(f).splitlines()
        sources.append(str(f.relative_to(project)))
    pp = root / "pyproject.toml"
    if pp.exists():
        try:
            data = tomllib.loads(read_text_any(pp))
            proj = data.get("project", {})
            if proj.get("name"):
                own.add(proj["name"].lower().replace("_", "-"))
            reqs += proj.get("dependencies", []) or []
            poetry = data.get("tool", {}).get("poetry", {})
            if poetry.get("name"):
                own.add(poetry["name"].lower().replace("_", "-"))
            reqs += [k if v in ("*", "") else k for k, v in (poetry.get("dependencies") or {}).items() if k != "python"]
            sources.append("proj_with_test/pyproject.toml")
        except Exception:                               # noqa: BLE001
            pass
    sp = root / "setup.py"
    if sp.exists():
        try:
            tree = ast.parse(read_text_any(sp))
            for node in ast.walk(tree):
                if isinstance(node, ast.keyword) and node.arg == "install_requires":
                    reqs += [x for x in ast.literal_eval(node.value) if isinstance(x, str)]
                if isinstance(node, ast.keyword) and node.arg == "name":
                    try:
                        own.add(str(ast.literal_eval(node.value)).lower().replace("_", "-"))
                    except Exception:                   # noqa: BLE001
                        pass
            sources.append("proj_with_test/setup.py")
        except Exception:                               # noqa: BLE001
            pass
    return [r for r in _clean(reqs, own) if not r.lower().startswith(("pytest", "black", "flake8", "isort", "mypy",
                                                                       "ruff", "pylint", "coverage"))], sources


def build(project: Path, venv: Path, freeze_in: Path | None = None, freeze_out: Path | None = None,
          base_python: str = "/usr/bin/python3") -> str:
    venv = venv.resolve()
    subprocess.run([base_python, "-m", "venv", "--system-site-packages", str(venv)], check=True)
    py = str(venv / "bin" / "python")
    report = {"project": project.name, "installed": [], "failed": [], "sources": []}
    if freeze_in and freeze_in.exists() and freeze_in.read_text().strip():
        r = subprocess.run([py, "-m", "pip", "install", "-q", "--no-deps", "-r", str(freeze_in)],
                           capture_output=True, text=True, timeout=1800)
        report["from_freeze"] = str(freeze_in)
        report["ok"] = r.returncode == 0
        if r.returncode:
            report["failed"].append(r.stderr[-600:])
    else:
        reqs, report["sources"] = declared_dependencies(project)
        cons = []                                                             # keep the shared base pins
        if CONSTRAINTS.exists():
            pins = [re.sub(r"\[.*?\]", "", l.split("#")[0]).strip() for l in CONSTRAINTS.read_text().splitlines()]
            pins = [l for l in pins if re.search(r"[<>=]", l)]
            cf = venv / "constraints.txt"
            cf.write_text("\n".join(pins) + "\n")
            cons = ["-c", str(cf)]
        for imp, dist in imported_packages(project):                          # undeclared imports
            if subprocess.run([py, "-c", f"import {imp}"], capture_output=True).returncode != 0:
                if dist.lower() not in {re.split(r"[\s<>=!~;\[@]", q, 1)[0].lower() for q in reqs}:
                    reqs.append(dist)
                    report.setdefault("inferred_from_imports", []).append(dist)
        if reqs:
            r = subprocess.run([py, "-m", "pip", "install", "-q", *cons, *reqs], capture_output=True, text=True, timeout=1800)
            if r.returncode == 0:
                report["installed"] = reqs
            else:                                       # fall back to one at a time, keeping what installs
                for q in reqs:
                    r1 = subprocess.run([py, "-m", "pip", "install", "-q", *cons, q], capture_output=True, text=True, timeout=900)
                    (report["installed"] if r1.returncode == 0 else report["failed"]).append(q)
    if freeze_out:
        f = subprocess.run([py, "-m", "pip", "freeze", "--local"], capture_output=True, text=True)
        freeze_out.write_text(f.stdout)
    (venv / "env_report.json").write_text(json.dumps(report, indent=1))
    return py


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project", type=Path)
    ap.add_argument("venv", type=Path)
    ap.add_argument("--freeze-in", type=Path)
    ap.add_argument("--freeze-out", type=Path)
    ap.add_argument("--base-python", default="/usr/bin/python3")
    a = ap.parse_args()
    py = build(a.project, a.venv, a.freeze_in, a.freeze_out, a.base_python)
    print(json.dumps(json.loads((a.venv / "env_report.json").read_text())))
    print(py)


if __name__ == "__main__":
    sys.exit(main())
