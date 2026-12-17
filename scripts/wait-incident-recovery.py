"""Wait for the rollback generation, not a stale previous rollout condition.

Operator-only: never exposed through an agent tool. Success uses the incident
collector's same strict recovery predicate; API errors remain failures.
"""

import json
import runpy
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def wait_recovered(read, recovered, *, timeout=120, clock=time.monotonic, sleep=time.sleep):
    deadline = clock() + timeout
    first = read()
    metadata = first.get("metadata", {})
    generation, uid = metadata.get("generation"), metadata.get("uid")
    if not isinstance(generation, int) or not uid:
        raise ValueError("Recovery target lacks generation/identity")
    observation = first
    while True:
        current = observation.get("metadata", {})
        if current.get("generation") != generation or current.get("uid") != uid:
            raise ValueError("Recovery target changed during observation")
        if current.get("labels", {}).get("demo-purpose") != "controlled-incident":
            raise ValueError("Recovery target is not the owned controlled incident")
        if recovered(observation, True):
            return generation
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("Rollback did not reach current-generation recovery within deadline")
        sleep(min(1, remaining))
        observation = read()


def main():
    demo = runpy.run_path(str(ROOT / "scripts/demo.py"))["Demo"]()
    demo.owned()
    phase = runpy.run_path(str(ROOT / "scripts/incident-report.py"))["phase_matches"]

    def read():
        return json.loads(
            demo.kube(
                "-n", "bluecrest", "get", "deployment", "incident-demo", "-o", "json", timeout=5
            )
        )

    try:
        generation = wait_recovered(read, phase)
    except (ValueError, TimeoutError, RuntimeError):
        print("Incident rollback recovery failed; current generation/readiness was not verified")
        return 1
    print(f"Incident rollback generation {generation} is observed, updated and ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
