#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO_SCRIPT="$ROOT_DIR/Cardiology Chest Pain Triage/periop-anesthesia-agent-main/scripts/start-demo.sh"

if [[ ! -f "$DEMO_SCRIPT" ]]; then
  echo "Demo startup script not found: $DEMO_SCRIPT" >&2
  exit 1
fi

exec bash "$DEMO_SCRIPT" "$@"
