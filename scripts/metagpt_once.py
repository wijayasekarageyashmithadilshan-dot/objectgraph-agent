"""Run MetaGPT once, as published (v0.8.1 defaults), on one requirement file. Runs inside the MetaGPT venv.

    python metagpt_once.py idea.txt project_name

Settings are MetaGPT's own defaults for `metagpt "<idea>"`: investment 3.0, n_round 5, code review on,
QA tests off, implementation on. The LLM is set in $HOME/.metagpt/config2.yaml (written by run_metagpt.py)
and points at the local relay, which holds the key and the token cap.
"""
import sys
from pathlib import Path

from metagpt.software_company import generate_repo

idea = Path(sys.argv[1]).read_text(encoding="utf-8")
generate_repo(idea, investment=3.0, n_round=5, code_review=True, run_tests=False, implement=True,
              project_name=sys.argv[2])
