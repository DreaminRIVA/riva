#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PORT_BIN_NAME="RIVA_PORT_ALLES"
exec "$SCRIPT_DIR/start_riva.sh" "$@"
