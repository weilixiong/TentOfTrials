#!/usr/bin/env python3
"""Independent parser fixture tests for tools/log_aggregator.py.

Fixtures live in parser_fixtures.json and were hand-written from
representative log lines; expected values come from format semantics,
not from running the parsers. Run: python3 -m unittest tools.test_parser_fixtures
or: python3 tools/test_parser_fixtures.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_aggregator import JSONLogParser, TextLogParser, NginxLogParser, LogAggregator

FIXTURES = json.loads((Path(__file__).parent / "parser_fixtures.json").read_text())


class TestJSONFixtures(unittest.TestCase):
    def test_json_fixtures(self):
        parser = JSONLogParser()
        for fx in FIXTURES["json"]:
            with self.subTest(line=fx["line"][:40]):
                entry = parser.parse(fx["line"])
                self.assertIsNotNone(entry)
                exp = fx["expect"]
                self.assertEqual(entry["format"], exp["format"])
                self.assertEqual(entry["timestamp"], exp["timestamp"])
                self.assertEqual(entry["level"], exp["level"])
                self.assertEqual(entry["service"], exp["service"])
                self.assertEqual(entry["message"], exp["message"])
                if "fields_status" in exp:
                    self.assertEqual(entry["fields"]["status"], exp["fields_status"])
                if "fields_retries" in exp:
                    self.assertEqual(entry["fields"]["retries"], exp["fields_retries"])


class TestTextFixtures(unittest.TestCase):
    def test_text_fixtures(self):
        parser = TextLogParser()
        for fx in FIXTURES["text"]:
            with self.subTest(line=fx["line"][:40]):
                entry = parser.parse(fx["line"])
                self.assertIsNotNone(entry)
                exp = fx["expect"]
                self.assertEqual(entry["format"], exp["format"])
                self.assertEqual(entry["level"], exp["level"])
                if "timestamp" in exp:
                    self.assertEqual(entry["timestamp"], exp["timestamp"])
                if "service" in exp:
                    self.assertEqual(entry["service"], exp["service"])


class TestNginxFixtures(unittest.TestCase):
    def test_nginx_fixtures(self):
        parser = NginxLogParser()
        for fx in FIXTURES["nginx"]:
            with self.subTest(line=fx["line"][:40]):
                entry = parser.parse(fx["line"])
                self.assertIsNotNone(entry)
                exp = fx["expect"]
                self.assertEqual(entry["format"], exp["format"])
                self.assertEqual(entry["level"], exp["level"])
                self.assertEqual(entry["fields"]["status"], exp["status"])
                if "timestamp" in exp:
                    self.assertEqual(entry["timestamp"], exp["timestamp"])
                if "service" in exp:
                    self.assertEqual(entry["service"], exp["service"])
                if "message" in exp:
                    self.assertEqual(entry["message"], exp["message"])
                if "remote_addr" in exp:
                    self.assertEqual(entry["fields"]["remote_addr"], exp["remote_addr"])
                if "remote_user" in exp:
                    self.assertEqual(entry["fields"]["remote_user"], exp["remote_user"])
                if "referer" in exp:
                    self.assertEqual(entry["fields"]["referer"], exp["referer"])


class TestMalformed(unittest.TestCase):
    def test_malformed_lines_do_not_crash(self):
        jp, tp, np_ = JSONLogParser(), TextLogParser(), NginxLogParser()
        agg = LogAggregator()
        for fx in FIXTURES["malformed"]:
            with self.subTest(line=fx["line"][:40]):
                exp = fx["expect"]
                if exp.get("json") is None and "json" in exp:
                    self.assertIsNone(jp.parse(fx["line"]))
                if exp.get("nginx") is None and "nginx" in exp:
                    self.assertIsNone(np_.parse(fx["line"]))
                if "text_level" in exp:
                    entry = tp.parse(fx["line"])
                    self.assertIsNotNone(entry)
                    self.assertEqual(entry["level"], exp["text_level"])
                    self.assertEqual(entry["timestamp"], exp["text_timestamp"])
                if exp.get("all_null"):
                    self.assertIsNone(jp.parse(fx["line"]))
                    self.assertIsNone(tp.parse(fx["line"]))
                    self.assertIsNone(np_.parse(fx["line"]))
                # The aggregator must survive every malformed line.
                agg._parse_line(fx["line"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
