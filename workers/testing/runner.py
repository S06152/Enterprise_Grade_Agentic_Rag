import json
import subprocess
import sys
from pathlib import Path

from workers.testing.suite_registry import get_approved_suite


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run_approved_suite(suite_id: str) -> dict:
    suite = get_approved_suite(suite_id)

    test_path = PROJECT_ROOT / suite.test_path

    if not test_path.is_dir():
        return {
            "suite_id": suite_id,
            "status": "error",
            "error_message": "Approved test directory is missing.",
        }

    command = [
        sys.executable,
        "-m",
        "pytest",
        str(test_path),
        "-q",
        "--disable-warnings",
    ]

    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=suite.timeout_seconds,
            check=False,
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
            "error_output": result.stderr[-3000:],
        }

    except subprocess.TimeoutExpired:
        return {
            "suite_id": suite_id,
            "status": "error",
            "error_message": "Test execution timed out.",
        }


if __name__ == "__main__":
    result = run_approved_suite("phase_01")
    print(json.dumps(result, indent=2))