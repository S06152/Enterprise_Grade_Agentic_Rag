from dataclasses import dataclass


@dataclass(frozen=True)
class TestSuite:
    suite_id: str
    test_path: str
    timeout_seconds: int = 120


APPROVED_SUITES = {
    "phase_01": TestSuite(
        suite_id="phase_01",
        test_path="tests/phase_01",
        timeout_seconds=120,
    ),
}


def get_approved_suite(suite_id: str) -> TestSuite:
    suite = APPROVED_SUITES.get(suite_id)

    if suite is None:
        raise ValueError("Test suite is not approved.")

    return suite