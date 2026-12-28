#!/usr/bin/env bash
# Start RADIANT-Visual with Docker Compose. Run from this folder.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || { echo "No .env found. Run: cp .env.example .env  and fill it in."; exit 1; }
mkdir -p out
docker compose up -d --build
echo "RADIANT-Visual is running at http://localhost:8070"
