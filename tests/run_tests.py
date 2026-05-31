#!/usr/bin/env python3
"""Run all tests for LeadGen Agency."""

import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

TEST_MODULES = [
    "test_scoring",
    "test_campaign_manager",
    "test_dedupe",
    "test_config",
]


def run_all():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    for module_name in TEST_MODULES:
        try:
            module = __import__(module_name)
            suite.addTests(loader.loadTestsFromModule(module))
            print(f"  [v] Loaded: {module_name}")
        except ImportError as e:
            print(f"  [!] Skipped {module_name}: {e}")

    print(f"\n{'='*55}")
    print(f"  Running {suite.countTestCases()} tests...")
    print(f"{'='*55}\n")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print(f"\n{'='*55}")
    print(f"  RESULTS")
    print(f"{'='*55}")
    print(f"  Ran:      {result.testsRun}")
    print(f"  Passed:   {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  Failures: {len(result.failures)}")
    print(f"  Errors:   {len(result.errors)}")

    if result.wasSuccessful():
        print(f"\n  [v] ALL TESTS PASSED")
    else:
        print(f"\n  [!] SOME TESTS FAILED")
        for test, traceback in result.failures + result.errors:
            print(f"\n  {test}")
            print(f"  {traceback.splitlines()[-1] if traceback else ''}")

    return result.wasSuccessful()


if __name__ == "__main__":
    os.chdir(BASE_DIR)
    success = run_all()
    sys.exit(0 if success else 1)
