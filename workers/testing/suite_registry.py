from dataclasses import dataclass


@dataclass(frozen=True)
class TestSuite:
    suite_id: str
    test_path: str


APPROVED_SUITES = {
    "phase_01": TestSuite(
        suite_id="phase_01",
        test_path="tests/phase_01",
    )
}