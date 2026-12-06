#!/usr/bin/env python3
"""Regression tests for issue #1: host-OS procfs fallback compatibility."""
import ctypes
import importlib.util
import io
from pathlib import Path
import types
import unittest
from unittest import mock

PATH=Path(__file__).resolve().parents[1]/"tools"/"health_check.py"
spec=importlib.util.spec_from_file_location("health_check_bounty",PATH)
health=importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)
original_open=open

def proc_missing(path,*args,**kwargs):
    if str(path) in ("/proc/meminfo","/proc/loadavg"):
        raise FileNotFoundError("procfs unavailable")
    return original_open(path,*args,**kwargs)

def fake_sysconf(value):
    values={"SC_PAGE_SIZE":4096,"SC_PHYS_PAGES":1_000_000,
            "SC_AVPHYS_PAGES":250_000}
    return values[value]

class CrossPlatformHealthChecks(unittest.TestCase):
    def test_linux_procfs_memory_preserved(self):
        text="MemTotal: 1000000 kB\nMemAvailable: 900000 kB\n"
        def get(path,*args,**kwargs):
            if str(path)=="/proc/meminfo":
                return io.StringIO(text)
            return original_open(path,*args,**kwargs)
        with mock.patch("builtins.open",side_effect=get):
            status,detail,value=health.check_memory_usage()
        self.assertEqual(status,"OK")
        self.assertAlmostEqual(value,10)
        self.assertIn("10.0% used",detail)

    def test_linux_procfs_load_preserved(self):
        with mock.patch("builtins.open",side_effect=lambda path,*args,**kw:
                        io.StringIO("1.5 2.0 3.0 1/100 1") if str(path)=="/proc/loadavg"
                        else original_open(path,*args,**kw)),mock.patch.object(
                        health.os,"cpu_count",return_value=4):
            result=health.check_load_average()
        self.assertEqual(result[0],"OK")
        self.assertEqual(result[2],1.5)
        self.assertIn("4 cores",result[1])

    def test_nonlinux_posix_memory_fallback(self):
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
                 health.os,"sysconf",side_effect=fake_sysconf,create=True),mock.patch.object(
                 health.sys,"platform","freebsd"):
            status,detail,value=health.check_memory_usage()
        self.assertEqual(status,"OK")
        self.assertAlmostEqual(value,75)
        self.assertIn("75.0% used",detail)

    def test_nonlinux_posix_critical_threshold(self):
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
                health.os,"sysconf",side_effect=lambda name: 4096 if name=="SC_PAGE_SIZE"
                else (1000 if name=="SC_PHYS_PAGES" else 50),create=True),mock.patch.object(
                health.sys,"platform","freebsd"):
            result=health.check_memory_usage()
        self.assertEqual(result[0],"CRITICAL")
        self.assertAlmostEqual(result[2],95)

    def test_macos_vmstat_and_sysctl_without_procfs(self):
        vm="Mach Virtual Memory Statistics: (page size of 4096 bytes)\nPages free: 25.\nPages inactive: 20.\nPages speculative: 10.\nPages purgeable: 5.\n"
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
             health.sys,"platform","darwin"),mock.patch.object(
             health.subprocess,"check_output",side_effect=["409600\n",vm]) as calls:
            total,available=health._fallback_memory_bytes()
        self.assertEqual(total,409600)
        self.assertEqual(available,245760)
        self.assertEqual(calls.call_count,2)
        self.assertEqual(calls.call_args_list[0].args[0],
                         ["sysctl","-n","hw.memsize"])

    def test_windows_native_physical_memory_fallback(self):
        def fill_struct(ptr):
            ptr._obj.ullTotalPhys=4*(1024**3)
            ptr._obj.ullAvailPhys=1*(1024**3)
            return 1
        mock_windll=types.SimpleNamespace(
             kernel32=types.SimpleNamespace(GlobalMemoryStatusEx=fill_struct))
        with mock.patch.object(health.sys,"platform","win32"),mock.patch.object(
             ctypes,"windll",new=mock_windll,create=True):
            total,available=health._fallback_memory_bytes()
        self.assertEqual(total,4*(1024**3))
        self.assertEqual(available,1024**3)

    def test_missing_procfs_load_uses_standard_library(self):
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
             health.os,"getloadavg",return_value=(2.0,1.0,.5),create=True),mock.patch.object(
             health.os,"cpu_count",return_value=4):
            status,detail,value=health.check_load_average()
        self.assertEqual((status,value),("OK",2.0))
        self.assertIn("50% of 4 cores",detail)

    def test_missing_procfs_load_without_fallback_is_warning(self):
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
             health.os,"getloadavg",side_effect=OSError("unsupported"),create=True):
            status,detail,value=health.check_load_average()
        self.assertEqual((status,value),("WARNING",0))
        self.assertIn("unsupported",detail)

    def test_missing_procfs_memory_without_fallback_is_warning(self):
        with mock.patch("builtins.open",side_effect=proc_missing),mock.patch.object(
             health,"_fallback_memory_bytes",side_effect=OSError("unsupported")):
            status,detail,value=health.check_memory_usage()
        self.assertEqual((status,value),("WARNING",0))
        self.assertIn("unsupported",detail)

    def test_json_output_preserves_system_schema(self):
        # No service or infrastructure network connections for unknown service.
        with mock.patch.object(health,"check_disk_usage",return_value=("OK","disk",1)),mock.patch.object(
             health,"check_memory_usage",return_value=("WARNING","memory",81)),mock.patch.object(
             health,"check_load_average",return_value=("OK","load",1)):
            report=health.run_health_checks(service="__nonexistent__",json_output=True)
        self.assertIn("overall_status",report)
        self.assertIn("system",report)
        self.assertEqual(set(report["system"]),{"disk","memory","load"})
        self.assertEqual(report["system"]["memory"],{"status":"WARNING","detail":"memory"})
        self.assertEqual(report["overall_status"],"OK")

if __name__=="__main__":
    unittest.main()
