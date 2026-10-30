"""Bounded, standard-library-only child for startup-chain contract tests.

This entry point never imports project runtimes, scientific libraries, models,
CUDA, historical artifacts, or training data.  Every file it creates belongs to
the explicitly supplied new synthetic output directory.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback


VERSION = "trc1-startup-synthetic-child-v1"
CASES = ("success", "capability_failure", "fatal", "sleep", "bad_schema")


def write_new_json(path: Path, value: object) -> None:
    """Publish a new immutable fixture; never overwrite an existing file."""
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with path.open("xb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def prepare_directory(raw_path: str) -> Path:
    """Create the declared directory, accepting only an existing empty one."""
    output = Path(os.path.abspath(raw_path))
    # Avoid depending on strict Path.resolve on Windows.  This child accepts no
    # historical paths: its caller authenticates the new owned directory.
    if output.is_symlink():
        raise RuntimeError("Synthetic output directory must not be a symbolic link")
    output.mkdir(parents=True, exist_ok=True)
    if not output.is_dir() or any(output.iterdir()):
        raise RuntimeError("Synthetic child requires a new or empty output directory")
    return output


def result(args: argparse.Namespace, passed: bool, errors: list[str], observations: dict) -> dict:
    return {
        "version": VERSION,
        "run_id": args.run_id,
        "worker_id": args.worker_id,
        "passed": passed,
        "required_capabilities_passed": passed,
        "errors": errors,
        "observations": observations,
        "synthetic_only": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=CASES)
    parser.add_argument("--output", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--worker-id", required=True)
    args = parser.parse_args()
    if not args.run_id.strip() or not args.worker_id.strip():
        parser.error("run-id and worker-id must be nonempty")

    output = prepare_directory(args.output)
    write_new_json(output / "begin.json", {
        "version": VERSION,
        "run_id": args.run_id,
        "worker_id": args.worker_id,
        "case": args.case,
        "synthetic_only": True,
    })
    print(json.dumps({"event": "child_started", "case": args.case,
                      "run_id": args.run_id, "worker_id": args.worker_id}), flush=True)

    if args.case == "fatal":
        print("synthetic fatal-exit fixture", file=sys.stderr, flush=True)
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(7)

    if args.case == "sleep":
        # The parent must enforce its predeclared timeout and terminate this
        # process.  The finite fallback prevents an orphan from sleeping forever.
        time.sleep(30)

    observations = {"case": args.case, "stdlib_only": True,
                    "cuda_loaded": False, "training_started": False}
    if args.case == "success":
        fixture = {"kind": "known_synthetic_json", "integers": [2, 3, 5],
                   "text": "synthetic-only"}
        fixture_path = output / "fixture.json"
        write_new_json(fixture_path, fixture)
        observed = json.loads(fixture_path.read_text(encoding="utf-8"))
        passed = observed == fixture
        observations["fixture_roundtrip_passed"] = passed
        final = result(args, passed, [] if passed else ["fixture_roundtrip_mismatch"], observations)
        code = 0 if passed else 2
    elif args.case == "capability_failure":
        final = result(args, False, ["intentional_synthetic_capability_failure"], observations)
        code = 2
    elif args.case == "bad_schema":
        final = result(args, True, [], observations)
        del final["passed"]  # Deliberate contract violation for parent validation.
        code = 0
    else:
        final = result(args, True, [], observations)
        observations["sleep_fallback_completed"] = True
        code = 0

    write_new_json(output / "result.json", final)
    print(json.dumps({"event": "child_finished", "raw_exit_code": code,
                      "run_id": args.run_id, "worker_id": args.worker_id}), flush=True)
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()
        raise SystemExit(3)

