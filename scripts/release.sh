#!/usr/bin/env bash
# Tag the version of pyproject.toml and give it to the installed commands.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch --quiet --tags origin
[[ -z "$(git status --porcelain)" ]] || { echo "Commit the changes first." >&2; exit 1; }
[[ "$(git rev-parse HEAD)" == "$(git rev-parse origin/main)" ]] || { echo "Push main first." >&2; exit 1; }
version="v$(uv version --short)"
if git rev-parse --quiet --verify "refs/tags/$version" >/dev/null; then
  echo "$version exists. Set a new version in pyproject.toml." >&2
  exit 1
fi
./scripts/check-repository.sh
git tag "$version"
# A push without force refuses to move `stable` back.
git push --atomic origin "$version" HEAD:refs/heads/stable
