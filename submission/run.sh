#!/bin/sh
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
python3 scripts/restore_submission_assets.py
exec python3 scripts/web_app.py --profile expanded "$@"
