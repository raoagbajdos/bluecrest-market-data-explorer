"""Versioned case loader; the required manifest is independent of selected nodes."""

import hashlib
import json
import os
from pathlib import Path

from market_explorer.evaluation_models import EvaluationCase

ROOT = Path(os.environ.get("MARKET_PROJECT_ROOT", ".")).resolve()
CASE_FILE = ROOT / "evals/cases/v1.json"
MANIFEST = ROOT / "evals/required-v1.json"


def load_cases(path=CASE_FILE, manifest=MANIFEST):
    raw = Path(path).read_bytes()
    body = json.loads(raw)
    cases = [EvaluationCase.model_validate(case) for case in body["cases"]]
    ids = [case.case_id for case in cases]
    manifest_body = json.loads(Path(manifest).read_text())
    if manifest_body["version"] != body["version"]:
        raise ValueError("Case and required manifest versions differ")
    required = manifest_body["required_case_ids"]
    if (
        not ids
        or len(ids) != len(set(ids))
        or len(required) != len(set(required))
        or set(ids) != set(required)
    ):
        raise ValueError("Empty, duplicate or missing required evaluation cases")
    return body["version"], hashlib.sha256(raw).hexdigest(), cases
