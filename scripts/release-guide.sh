#!/usr/bin/env bash
# release-guide.sh - Tag a guide release (guide-vX.Y.Z) and push the tag.
# .github/workflows/guide-release.yml builds and publishes the JSON from it.
#
# Tag after the features the guide describes have shipped: the gateway serves
# the new text within minutes, and describing a tool option users don't have
# yet is worse than describing the old one for a few more days.
#
# Usage: scripts/release-guide.sh [patch|minor|major]   (default: patch)

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -n $(git status -s) ]]; then
  echo "Working directory has uncommitted changes" >&2
  exit 1
fi
if [[ $(git rev-parse --abbrev-ref HEAD) != "main" ]]; then
  echo "Release from main" >&2
  exit 1
fi

python3 scripts/build-guide.py --check

current=$(git tag --list 'guide-v*' --sort=-v:refname | head -1 | sed 's/^guide-v//')
current=${current:-0.0.0}
IFS='.' read -r major minor patch <<< "$current"
case "${1:-patch}" in
  patch) next="$major.$minor.$((patch + 1))" ;;
  minor) next="$major.$((minor + 1)).0" ;;
  major) next="$((major + 1)).0.0" ;;
  *) echo "Usage: $0 [patch|minor|major]" >&2; exit 1 ;;
esac

echo "Guide $current -> $next (tag guide-v$next on $(git rev-parse --short HEAD))"
read -r -p "Type 'yes' to tag and push: " response
[[ "$response" == "yes" ]] || { echo "Cancelled."; exit 0; }

git tag "guide-v$next"
git push origin "guide-v$next"
echo "Pushed guide-v$next; guide-release.yml is publishing it."
