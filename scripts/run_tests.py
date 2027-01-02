"""Run command-engine tests and repository-root certificate tests once each."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    combined = unittest.TestSuite()
    for directory in (ROOT / "tests", ROOT):
        suite = unittest.TestLoader().discover(str(directory), pattern="test_*.py")
        count = suite.countTestCases()
        print(f"{directory.relative_to(ROOT)}: {count} tests", flush=True)
        if count == 0:
            raise SystemExit("Expected both suites to contain tests")
        combined.addTests(suite)
    result = unittest.TextTestRunner(verbosity=2 if "-v" in sys.argv else 1).run(combined)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
