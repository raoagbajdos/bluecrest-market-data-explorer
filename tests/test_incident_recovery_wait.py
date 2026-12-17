"""Actual recovery predicate with deterministic controller observations and clock."""

import copy
import runpy
from pathlib import Path

import pytest

WAIT = runpy.run_path(str(Path("scripts/wait-incident-recovery.py").resolve()))["wait_recovered"]
PHASE = runpy.run_path(str(Path("scripts/incident-report.py").resolve()))["phase_matches"]


def deployment(observed, reason, *, replicas=1):
    return {
        "metadata": {
            "generation": 3,
            "uid": "incident-uid",
            "labels": {"demo-purpose": "controlled-incident"},
        },
        "spec": {"replicas": 1},
        "status": {
            "observedGeneration": observed,
            "replicas": replicas,
            "updatedReplicas": 1,
            "readyReplicas": 1,
            "conditions": [
                {
                    "type": "Progressing",
                    "status": "False" if reason == "ProgressDeadlineExceeded" else "True",
                    "reason": reason,
                }
            ],
        },
    }


def test_previous_failed_condition_cannot_abort_new_rollback_generation():
    observations = iter(
        [
            deployment(2, "ProgressDeadlineExceeded"),
            deployment(3, "ReplicaSetUpdated", replicas=2),
            deployment(3, "NewReplicaSetAvailable"),
        ]
    )
    times = iter([0, 0, 1])
    sleeps = []
    assert (
        WAIT(lambda: next(observations), PHASE, clock=lambda: next(times), sleep=sleeps.append) == 3
    )
    assert len(sleeps) == 2


def test_unrecovered_or_failed_rollback_never_passes_deadline():
    bad = deployment(3, "ProgressDeadlineExceeded", replicas=2)
    times = iter([0, 0, 2])
    with pytest.raises(TimeoutError):
        WAIT(lambda: bad, PHASE, timeout=2, clock=lambda: next(times), sleep=lambda _: None)


def test_api_failure_is_not_a_success_or_retry_loop():
    def read():
        raise RuntimeError("API unavailable")

    with pytest.raises(RuntimeError):
        WAIT(read, PHASE)


def test_concurrent_revision_change_is_rejected():
    old = deployment(2, "ProgressDeadlineExceeded")
    changed = copy.deepcopy(old)
    changed["metadata"]["generation"] = 4
    rows = iter([old, changed])
    with pytest.raises(ValueError, match="target changed"):
        WAIT(lambda: next(rows), PHASE, sleep=lambda _: None)
