#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --locked
uv run --frozen ruff format --check .
uv run --frozen ruff check .
uv run --frozen mypy
uv run --frozen pytest -q
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
uv build --wheel --out-dir "$tmp"
uv venv "$tmp/clean"
uv pip install --python "$tmp/clean" "$tmp"/*.whl
"$tmp/clean/bin/popster" --version
"$tmp/clean/bin/popster" setup "$tmp/example"
test -s "$tmp/example/.claude/skills/popster/SKILL.md"
