#!/usr/bin/env bash
# Start the chat app without Docker. Uses the LangChain environment in .venv when there is one.
#   ./run.sh                       last database used
#   ./run.sh --kb /path/to/folder  a given database
set -euo pipefail
cd "$(dirname "$0")"
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
exec "$PY" -m radiant_visual chat "$@"
