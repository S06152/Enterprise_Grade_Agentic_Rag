import json
import subprocess
import sys

from pathlib import Path

from workers.testing.suite_registry import APPROVED_SUITES


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run_suite(suite_id: str):

    if suite_id not in APPROVED_SUITES:
        raise ValueError("Unapproved test suite.")

    suite = APPROVED_SUITES[suite_id]

    command = [
        sys.executable,
        "-m",
        "pytest",
        suite.test_path,
        "-q",
        "--disable-warnings",
    ]

    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            shell=False,
        )

        return {
            "suite_id": suite_id,
            "status": (
                "passed"
                if result.returncode == 0
                else "failed"
            ),
            "exit_code": result.returncode,
            "output": result.stdout[-10000:],
            "errors": result.stderr[-3000:],
        }

    except subprocess.TimeoutExpired:
        return {
            "suite_id": suite_id,
            "status": "error",
            "errors": "Test execution timed out.",
        }


if __name__ == "__main__":

    results = run_suite("phase_01")

    print(json.dumps(results, indent=2))