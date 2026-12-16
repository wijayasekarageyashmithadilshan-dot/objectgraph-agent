"""Contract-first condition (plan v1.15, Experiment 4).

Builds a deterministic interface contract from the supplied design, with no model call:
for every file of the design, the names it must define (classes with their method signatures,
top-level functions, module variables). Every agent of a contract condition (G2c, G7c) receives
the same contract and the same rules, in addition to the inputs every condition receives.

The rules target the integration failures found in Experiment 3 (a name imported from a file
whose owner never defined it, circular imports, mixed import styles); they do not depend on
any test, on any reference code, or on the results of any run.
"""
from __future__ import annotations

import json
from pathlib import Path

from .realbench import parse_tree, resolve_paths

RULES = """# Interface contract (identical for every agent; follow it exactly)
Rules:
1. Every name listed under a file is defined in that file, and only there, with exactly this name and
   these parameters. The agent that owns the file writes it; if you own the file, define every name
   listed for it, even if no duty mentions it.
2. To use a name from another file, import it from its home file listed below and from nowhere else.
   Inside a package folder use a relative import of the home file (for example `from .node import
   ChainNode` for a file in the same folder); for a file at the project root use `import module` or
   `from module import Name`. Use the same style in every file you write.
3. If two files need each other, put the import inside the function or method that uses it, so that
   no circular import happens when a module is loaded.
4. Do not create files or modules that are not listed, and do not rename anything. Extra helpers
   stay private to your own file and start with an underscore.
"""


def _sig(fn: dict) -> str:
    ps = []
    for p in fn.get("parameters") or []:
        s = p.get("name", "")
        if p.get("type") and p["type"] != "Any":
            s += f": {p['type']}"
        if p.get("defaultValue") is not None:
            s += f" = {p['defaultValue']}"
        ps.append(s)
    ret = f" -> {fn['returnType']}" if fn.get("returnType") else ""
    return f"{fn['name']}({', '.join(ps)}){ret}"


def contract_from_uml(uml_json: Path) -> str:
    data = json.loads(Path(uml_json).read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    tree = Path(uml_json).parent / "tree.txt"
    paths = resolve_paths([m["name"] for m in modules],
                          parse_tree(tree.read_text(encoding="utf-8")) if tree.exists() else [])
    out = [RULES, "Home files and the names each must define:"]
    for m, path in sorted(zip(modules, paths), key=lambda x: x[1]):
        names = []
        for c in m.get("classes", []):
            meths = "; ".join(_sig(f) for f in c.get("methods") or [])
            names.append(f"  - class {c['name']}" + (f" with methods: {meths}" if meths else ""))
        for f in m.get("functions") or []:
            names.append(f"  - function {_sig(f)}")
        for v in m.get("variables") or []:
            names.append(f"  - variable {v['name']}")
        if names:
            out.append(f"- `{path}` defines:")
            out.extend(names)
    return "\n".join(out) + "\n"
