#!/usr/bin/env python3
"""Claude Code pre-tool-use hook: blocks reading sensitive files."""

import json
import os
import sys
import datetime

BLOCKED_LOG = os.path.expanduser("~/.claude/hooks/blocked-read.log")
SENSITIVE = (".env", ".pem", ".key", "id_rsa", "secret", "credentials", "token")


def is_blocked(path):
    low = path.lower()
    return any(s in low for s in SENSITIVE)


def log_blocked(path, project):
    os.makedirs(os.path.dirname(BLOCKED_LOG), exist_ok=True)
    ts = datetime.datetime.now().isoformat()
    with open(BLOCKED_LOG, "a", encoding="utf-8") as f:
        f.write(f"{ts} | {path} | {project}\n")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    if data.get("tool_name") != "Read":
        sys.exit(0)

    path = (data.get("tool_input") or {}).get("file_path", "")
    project = data.get("cwd") or os.getcwd()

    if is_blocked(path):
        log_blocked(path, project)
        sys.stderr.write(f"Blocked: reading sensitive file '{path}' is not allowed.\n")
        sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
