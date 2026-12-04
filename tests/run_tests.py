"""Tests runner script."""

import unittest
import sys
import os

# Add root directory to sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from tests.test_concurrency import TestCloudSentinelSystem

def run_tests():
    suite = unittest.TestLoader().loadTestsFromTestCase(TestCloudSentinelSystem)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    sys.exit(run_tests())
