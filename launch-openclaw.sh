#!/usr/bin/env bash
# Launch OpenClaw/Hermes with the Tent of Trials repo context pre-loaded.
# Usage: bash launch-openclaw.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

cat <<'CONTEXT'
# Tent of Trials — Repo Context for OpenClaw/Hermes

## Project purpose
Tent of Trials is a multi-language trading and risk platform (monorepo).

## Tech stack per directory
- backend/ : Rust (cargo) — microservices orchestration
- frontend/ : TypeScript/React (npm/Vite) — React 19
- market/ : Go (go build) — market data service
- frailbox/ : C (make) — C engine
- frailbox/engine/ : C++ (cmake >=3.28) — risk engine
- compliance/ : Java (javac) — ComplianceAuditor
- v2/ : Ruby — market stream
- frailbox/nfc/ : Lua — NFC scanner
- docs/openapi/ : Haskell (ghc) — OpenAPI specs
- tools/ : Lua — openapi diff/mock/pact

## Common dev commands
python3 build.py              # build all
python3 build.py -m backend,frontend  # specific
python3 build.py --clean      # clean
python3 build.py --release    # release (Rust)
python3 build.py --list       # list modules

## Coding conventions
- Always run `python3 build.py` after changes.
- Include diagnostic artifacts in PR.
- Missing toolchains are reported but don't abort build.

## Known pitfalls
- npm is .cmd on Windows; use shell=True in subprocess.
- Java may be 1.8 not 21.
- CMake must be >= 3.28.
- Set PYTHONIOENCODING=utf-8 on Windows.
- Diagnostic files are ~32MB.

## Where to start
- Backend: backend/Cargo.toml, then backend/src/main.rs
- Frontend: frontend/package.json, then frontend/src/main.tsx
- Market: market/go.mod, then market/main.go
- Build system: build.py top to bottom

## Build-and-diagnostic workflow
Always run `python3 build.py` after changes and include the diagnostic
artifacts (build-<commit>.logd + metadata.json) in your PR.
CONTEXT

echo ""
echo "Context loaded. Repo root: $ROOT"
echo "Run 'python3 build.py' to build."
