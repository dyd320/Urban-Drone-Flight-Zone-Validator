#!/bin/sh
# Use python3 if it works, otherwise python (Windows installers often add only "python").
if python3 -c "" >/dev/null 2>&1; then PY=python3; else PY=python; fi
exec "$PY" "$(dirname "$0")/src/main.py" "$@"
