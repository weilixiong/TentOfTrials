"""Focused tests for the cross-platform health check fallbacks (issue #1).

Simulates missing /proc files and verifies that check_memory_usage() and
check_load_average() still return meaningful (status, detail, value) tuples
via their standard-library fallbacks, and that the Linux /proc paths are
unchanged when /proc is present.

Runs with plain unittest (no third-party deps):
    python3 -m unittest tools.test_health_check_fallbacks
or standalone:
    python3 tools/test_health_check_fallbacks.py
"""

import builtins
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import health_check

_real_open = builtins.open


def _no_proc_open(path, *args, **kwargs):
    if isinstance(path, str) and path.startswith("/proc/"):
        raise FileNotFoundError(path)
    return _real_open(path, *args, **kwargs)


class TestFallbacksWithoutProc(unittest.TestCase):
    def test_memory_fallback_without_proc(self):
        with mock.patch.object(builtins, "open", _no_proc_open):
            status, detail, pct = health_check.check_memory_usage()
        self.assertIn(status, ("OK", "WARNING", "CRITICAL"))
        self.assertIsInstance(pct, float)
        # On POSIX the sysconf fallback supplies real values; anywhere else
        # the check must still degrade to the original WARNING shape.
        self.assertTrue(
            "sysconf fallback" in detail or detail.startswith("Cannot check"),
            f"unexpected detail: {detail}",
        )
        if hasattr(os, "sysconf"):
            self.assertIn("sysconf fallback", detail)

    def test_load_fallback_without_proc(self):
        with mock.patch.object(builtins, "open", _no_proc_open):
            status, detail, load = health_check.check_load_average()
        self.assertIn(status, ("OK", "WARNING", "CRITICAL"))
        self.assertIsInstance(load, float)
        if hasattr(os, "getloadavg"):
            self.assertIn("os.getloadavg fallback", detail)
            self.assertGreaterEqual(load, 0.0)


class TestLinuxProcPathsUnchanged(unittest.TestCase):
    @unittest.skipUnless(os.path.exists("/proc/meminfo"), "requires /proc")
    def test_memory_proc_path(self):
        status, detail, pct = health_check.check_memory_usage()
        self.assertIn(status, ("OK", "WARNING", "CRITICAL"))
        self.assertNotIn("fallback", detail)
        self.assertGreaterEqual(pct, 0.0)
        self.assertLessEqual(pct, 100.0)

    @unittest.skipUnless(os.path.exists("/proc/loadavg"), "requires /proc")
    def test_load_proc_path(self):
        status, detail, load = health_check.check_load_average()
        self.assertIn(status, ("OK", "WARNING", "CRITICAL"))
        self.assertNotIn("fallback", detail)
        self.assertGreaterEqual(load, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
