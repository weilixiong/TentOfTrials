#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from log_aggregator import JSONLogParser, TextLogParser, NginxLogParser
FIXTURES_DIR = Path(__file__).parent / "fixtures"
passed = 0
failed = 0
errors = []
def check(desc, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  PASS: {desc}")
    else:
        failed += 1
        errors.append(f"{desc}: {detail}")
        print(f"  FAIL: {desc} - {detail}")
def test_json_parser():
    print("\n=== JSON Log Parser ===")
    parser = JSONLogParser()
    lines = (FIXTURES_DIR / "json_logs.txt").read_text().strip().split("\n")
    r = parser.parse(lines[0])
    check("JSON line 1: parses", r is not None)
    if r:
        check("JSON line 1: format=json", r["format"] == "json")
        check("JSON line 1: level=INFO", r["level"] == "INFO")
        check("JSON line 1: service=auth", r["service"] == "auth")
        check("JSON line 1: message present", "User login successful" in r["message"])
        check("JSON line 1: timestamp present", r["timestamp"] is not None)
    r = parser.parse(lines[1])
    check("JSON line 2: level=ERROR", r is not None and r["level"] == "ERROR")
    r = parser.parse(lines[2])
    check("JSON line 3: level=WARN", r is not None and r["level"] == "WARN")
    r = parser.parse(lines[3])
    check("JSON line 4: parses with alt keys", r is not None)
    if r:
        check("JSON line 4: severity=CRITICAL", r["level"] == "CRITICAL")
        check("JSON line 4: logger=db", r["service"] == "db")
    r = parser.parse(lines[4])
    check("JSON line 5: parses with @timestamp", r is not None)
    if r:
        check("JSON line 5: lvl=DEBUG", r["level"] == "DEBUG")
        check("JSON line 5: app=scheduler", r["service"] == "scheduler")
    r = parser.parse(lines[5])
    check("JSON line 6: parses", r is not None)
    r = parser.parse(lines[6])
    check("JSON line 7: malformed returns None", r is None)
    r = parser.parse(lines[7])
    check("JSON line 8: level=ERROR", r is not None and r["level"] == "ERROR")
    if r:
        check("JSON line 8: tx_id in fields", r["fields"].get("tx_id") == "TX-99887")
def test_text_parser():
    print("\n=== Text Log Parser ===")
    parser = TextLogParser()
    lines = (FIXTURES_DIR / "text_logs.txt").read_text().strip().split("\n")
    r = parser.parse(lines[0])
    check("Text line 1: parses", r is not None)
    if r:
        check("Text line 1: format=text", r["format"] == "text")
        check("Text line 1: level=info", r["level"] == "info")
        check("Text line 1: service=auth", r["service"] == "auth")
        check("Text line 1: timestamp extracted", r["timestamp"] is not None)
    r = parser.parse(lines[1])
    check("Text line 2: level=error", r is not None and r["level"] == "error")
    r = parser.parse(lines[2])
    check("Text line 3: level=warn", r is not None and r["level"] == "warn")
    r = parser.parse(lines[3])
    check("Text line 4: level=error (CRITICAL)", r is not None and r["level"] == "error")
    r = parser.parse(lines[4])
    check("Text line 5: level=debug", r is not None and r["level"] == "debug")
    r = parser.parse(lines[5])
    check("Text line 6: level=info", r is not None and r["level"] == "info")
    r = parser.parse(lines[6])
    check("Text line 7: malformed does not crash", r is not None)
    if r:
        check("Text line 7: timestamp is None", r["timestamp"] is None)
        check("Text line 7: level=unknown", r["level"] == "unknown")
    r = parser.parse(lines[7])
    check("Text line 8: level=error", r is not None and r["level"] == "error")
def test_nginx_parser():
    print("\n=== Nginx Log Parser ===")
    parser = NginxLogParser()
    lines = (FIXTURES_DIR / "nginx_logs.txt").read_text().strip().split("\n")
    r = parser.parse(lines[0])
    check("Nginx line 1: parses", r is not None)
    if r:
        check("Nginx line 1: format=nginx", r["format"] == "nginx")
        check("Nginx line 1: service=nginx", r["service"] == "nginx")
        check("Nginx line 1: level=info (200)", r["level"] == "info")
        check("Nginx line 1: status=200", r["fields"]["status"] == 200)
        check("Nginx line 1: remote_addr", r["fields"]["remote_addr"] == "192.168.1.100")
        check("Nginx line 1: timestamp extracted", r["timestamp"] is not None)
    r = parser.parse(lines[1])
    check("Nginx line 2: level=warn (401)", r is not None and r["level"] == "warn")
    if r:
        check("Nginx line 2: status=401", r["fields"]["status"] == 401)
    r = parser.parse(lines[2])
    check("Nginx line 3: level=error (500)", r is not None and r["level"] == "error")
    if r:
        check("Nginx line 3: status=500", r["fields"]["status"] == 500)
    r = parser.parse(lines[3])
    check("Nginx line 4: level=info (304)", r is not None and r["level"] == "info")
    r = parser.parse(lines[4])
    check("Nginx line 5: parses", r is not None)
    r = parser.parse(lines[5])
    check("Nginx line 6: malformed returns None", r is None)
    r = parser.parse(lines[6])
    check("Nginx line 7: level=info (204)", r is not None and r["level"] == "info")
def test_edge_cases():
    print("\n=== Edge Cases ===")
    json_p = JSONLogParser()
    text_p = TextLogParser()
    nginx_p = NginxLogParser()
    check("JSON empty: returns None", json_p.parse("") is None)
    check("Text empty: returns None", text_p.parse("") is None)
    check("Nginx empty: returns None", nginx_p.parse("") is None)
    check("JSON whitespace: returns None", json_p.parse("   ") is None)
    check("Text whitespace: returns None", text_p.parse("   ") is None)
    check("JSON array: returns None", json_p.parse("[1,2,3]") is None)
    check("JSON string: returns None", json_p.parse('"hello"') is None)
    long_line = "2024-01-15 08:30:00 INFO [test] " + "x" * 10000
    r = text_p.parse(long_line)
    check("Text long line: does not crash", r is not None)
    r = json_p.parse('{"timestamp": "2024-01-15T08:30:00Z", "level": "INFO", "service": "test", "message": "Hello world"}')
    check("JSON basic: parses", r is not None)
def main():
    print("Parser Fixture Validation")
    print("=" * 50)
    print(f"Fixtures dir: {FIXTURES_DIR}")
    print(f"Fixture files: {', '.join(f.name for f in sorted(FIXTURES_DIR.iterdir()))}")
    test_json_parser()
    test_text_parser()
    test_nginx_parser()
    test_edge_cases()
    print("\n" + "=" * 50)
    print(f"Results: {passed} passed, {failed} failed")
    if errors:
        print("\nFailures:")
        for e in errors:
            print(f"  - {e}")
    print("=" * 50)
    return 0 if failed == 0 else 1
if __name__ == "__main__":
    sys.exit(main())
