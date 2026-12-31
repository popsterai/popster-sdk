#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --locked

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

check_static() {
  uv run --frozen ruff format --check .
  uv run --frozen ruff check .
  uv run --frozen mypy
}

check_pytest() {
  uv run --frozen pytest -q
}

check_wheel() {
  uv build --wheel --offline --out-dir "$tmp"
  uv venv --python .venv/bin/python "$tmp/clean"
  uv pip install --offline --python "$tmp/clean" "$tmp"/*.whl
  "$tmp/clean/bin/popster" --version
  "$tmp/clean/bin/popster" setup "$tmp/example"
  test -s "$tmp/example/.claude/skills/popster/SKILL.md"
}

pids=()
check_static &
pids+=("$!")
check_pytest &
pids+=("$!")
check_wheel &
pids+=("$!")

failed=0
for pid in "${pids[@]}"; do
  wait "$pid" || failed=1
done
exit "$failed"
