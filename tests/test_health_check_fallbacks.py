"""Focused tests for cross-platform health_check fallbacks."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import health_check as health  # noqa: E402

GIB = 1024 ** 3


class MemoryCheckTests(unittest.TestCase):
    def test_proc_meminfo_path_is_preserved_on_linux(self):
        meminfo = "MemTotal: 1000000 kB\nMemAvailable: 500000 kB\n"
        with patch("builtins.open", mock_open(read_data=meminfo)):
            status, detail, pct = health.check_memory_usage()

        self.assertEqual(status, "OK")
        self.assertAlmostEqual(pct, 50.0, places=3)
        self.assertIn("50.0% used", detail)

    def test_missing_proc_meminfo_uses_non_linux_fallback(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/meminfo")), \
                patch.object(health, "_memory_from_windows", return_value=(16 * GIB, 4 * GIB)), \
                patch.object(health, "_memory_from_sysconf", return_value=None), \
                patch.object(health, "_memory_from_macos", return_value=None):
            status, detail, pct = health.check_memory_usage()

        self.assertEqual(status, "OK")
        self.assertAlmostEqual(pct, 75.0, places=3)
        self.assertIn("75.0% used", detail)
        self.assertIn("GB", detail)

    def test_missing_proc_meminfo_uses_sysconf_fallback(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/meminfo")), \
                patch.object(health, "_memory_from_windows", return_value=None), \
                patch.object(health, "_memory_from_sysconf", return_value=(8 * GIB, 1 * GIB)), \
                patch.object(health, "_memory_from_macos", return_value=None):
            status, detail, pct = health.check_memory_usage()

        self.assertEqual(status, "WARNING")
        self.assertAlmostEqual(pct, 87.5, places=3)
        self.assertIn("87.5% used", detail)

    def test_all_memory_sources_missing_returns_warning_tuple(self):
        with patch.object(health, "_memory_from_proc", return_value=None), \
                patch.object(health, "_memory_from_windows", return_value=None), \
                patch.object(health, "_memory_from_sysconf", return_value=None), \
                patch.object(health, "_memory_from_macos", return_value=None):
            status, detail, pct = health.check_memory_usage()

        self.assertEqual(status, "WARNING")
        self.assertIsInstance(detail, str)
        self.assertIn("unavailable", detail.lower())
        self.assertEqual(pct, 0.0)

    def test_real_platform_fallback_returns_meaningful_tuple_when_proc_absent(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/meminfo")):
            status, detail, pct = health.check_memory_usage()

        self.assertIn(status, {"OK", "WARNING", "CRITICAL"})
        self.assertIsInstance(detail, str)
        self.assertTrue(detail)
        self.assertIsInstance(pct, float)


class LoadCheckTests(unittest.TestCase):
    def test_proc_loadavg_path_is_preserved(self):
        with patch("builtins.open", mock_open(read_data="2.00 1.50 1.00 1/100 123\n")), \
                patch.object(health.os, "cpu_count", return_value=4):
            status, detail, load = health.check_load_average()

        self.assertEqual(status, "OK")
        self.assertAlmostEqual(load, 2.0)
        self.assertIn("50% of 4 cores", detail)

    def test_missing_proc_loadavg_falls_back_to_getloadavg(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/loadavg")), \
                patch.object(health.os, "getloadavg", return_value=(1.0, 0.5, 0.2), create=True), \
                patch.object(health.os, "cpu_count", return_value=4):
            status, detail, load = health.check_load_average()

        self.assertEqual(status, "OK")
        self.assertAlmostEqual(load, 1.0)
        self.assertIn("Load: 1.0", detail)

    def test_missing_proc_loadavg_fallback_thresholds(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/loadavg")), \
                patch.object(health.os, "getloadavg", return_value=(3.2, 3.0, 2.0), create=True), \
                patch.object(health.os, "cpu_count", return_value=4):
            status, detail, load = health.check_load_average()

        self.assertEqual(status, "WARNING")
        self.assertAlmostEqual(load, 3.2)
        self.assertIn("80% of 4 cores", detail)

    def test_load_average_unavailable_returns_warning(self):
        with patch("builtins.open", side_effect=FileNotFoundError("/proc/loadavg")), \
                patch.object(health.os, "getloadavg", side_effect=OSError("not supported"), create=True):
            status, detail, load = health.check_load_average()

        self.assertEqual(status, "WARNING")
        self.assertIn("not available", detail.lower())
        self.assertEqual(load, 0.0)


class HealthOutputCompatibilityTests(unittest.TestCase):
    def test_json_and_text_report_contract_is_unchanged(self):
        with patch.object(health, "check_http_service", return_value=("OK", "HTTP 200", 200)), \
                patch.object(health, "check_tcp_port", return_value=("OK", "Connected (1.0ms)", 1.0)), \
                patch.object(health, "check_disk_usage", return_value=("OK", "20.0% used", 20.0)), \
                patch.object(health, "check_certificate_expiry", return_value=("OK", "expires later", 60)):
            results = health.run_health_checks()

        for key in ("timestamp", "hostname", "services", "infrastructure", "system", "overall_status"):
            self.assertIn(key, results)
        self.assertIn("memory", results["system"])
        self.assertIn("load", results["system"])
        for check_name in ("disk", "memory", "load"):
            self.assertIn(results["system"][check_name]["status"], {"OK", "WARNING", "CRITICAL"})
            self.assertIsInstance(results["system"][check_name]["detail"], str)

        payload = json.dumps(results)
        self.assertIn("overall_status", payload)

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            health.print_health_report(results)
        text = output.getvalue()
        self.assertIn("HEALTH CHECK REPORT", text)
        self.assertIn("System:", text)


if __name__ == "__main__":
    unittest.main()
