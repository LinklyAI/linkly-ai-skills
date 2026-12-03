#!/usr/bin/env bash
# package.sh - Release script for Linkly AI Skills
#
# This repository releases two things on their own tags:
#   - the guide (guide-vX.Y.Z): the JSON the `guide` tool serves, built from the
#     Markdown. Released whenever the text changes; scripts/release-guide.sh
#     tags it and guide-release.yml publishes it.
#   - the skill (vX.Y.Z): the files packaged into the skill ZIP. Released
#     rarely, since every release prompts its users to update. This script
#     bumps the version in the three places that carry it, commits, tags and
#     pushes; release.yml packages and publishes it -- building the ZIP locally
#     as well would produce two artifacts for the same version.
#
# The script works out which of the two changed since its last release,
# recommends what to release, and lets you choose.
#
# Usage:
#   ./scripts/package.sh          # interactive release flow

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
BOLD='\033[1m'
DIM='\033[2m'
NC='\033[0m'

# State
CURRENT_VERSION=""
NEW_VERSION=""
SKILL_CHANGED=0
GUIDE_CHANGED=0
TARGET=""
GUIDE_TMP=""

# The files release.yml packages into the skill ZIP.
SKILL_FILES=(skills/linkly-ai/SKILL.md SKILL.md LICENSE)
# The files the guide is built from.
GUIDE_SOURCES=(docs scripts/build-guide.py)

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# ============================================================================
# Helper Functions
# ============================================================================

print_ok() { echo -e "  ${GREEN}✓${NC} $1"; }
print_err() { echo -e "  ${RED}✗${NC} $1"; }
print_step() { echo -e "\n${BOLD}$1${NC}"; }

# The newest skill release tag (vX.Y.Z), or nothing.
last_skill_tag() {
  git -C "$ROOT_DIR" tag --list 'v*' --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -1
}

# The newest guide release tag (guide-vX.Y.Z), or nothing.
last_guide_tag() {
  git -C "$ROOT_DIR" tag --list 'guide-v*' --sort=-v:refname | grep -E '^guide-v[0-9]+\.[0-9]+\.[0-9]+$' | head -1
}

# ============================================================================
# Steps
# ============================================================================

check_workdir() {
  print_step "Step 1: Preflight Check"

  if [[ -n $(git -C "$ROOT_DIR" status -s) ]]; then
    print_err "Working directory has uncommitted changes"
    git -C "$ROOT_DIR" status -s
    exit 1
  fi
  print_ok "Working directory clean"

  if [[ $(git -C "$ROOT_DIR" rev-parse --abbrev-ref HEAD) != "main" ]]; then
    print_err "Release from main"
    exit 1
  fi
  git -C "$ROOT_DIR" fetch --quiet --tags origin main
  if [[ $(git -C "$ROOT_DIR" rev-parse HEAD) != $(git -C "$ROOT_DIR" rev-parse origin/main) ]]; then
    print_err "main is not the same as origin/main; pull or push first"
    exit 1
  fi
  print_ok "On main, up to date with origin"

  if ! command -v gh &> /dev/null; then
    print_err "gh CLI is required (brew install gh)"
    exit 1
  fi
  print_ok "gh CLI available"

  # Read current version from the latest skill tag. Only vX.Y.Z: the guide's
  # guide-vX.Y.Z tags share this repository and carry another version line.
  CURRENT_VERSION=$(last_skill_tag | sed 's/^v//')
  CURRENT_VERSION=${CURRENT_VERSION:-0.0.0}
  print_ok "Current version: $CURRENT_VERSION"
}

detect_changes() {
  print_step "Step 2: What Changed"

  local tag files
  tag=$(last_skill_tag)
  if [[ -z "$tag" ]]; then
    SKILL_CHANGED=1
    echo -e "  ${BOLD}skill${NC}: no release yet"
  else
    # Guide markers are HTML comments agents never act on: not a reason to
    # prompt every user to update.
    files=$(git -C "$ROOT_DIR" diff --name-only -I '^<!-- guide:' "$tag" HEAD -- "${SKILL_FILES[@]}")
    if [[ -n "$files" ]]; then
      SKILL_CHANGED=1
      echo -e "  ${BOLD}skill${NC}: changed since $tag"
      echo "$files" | sed 's/^/      /'
    else
      echo -e "  ${BOLD}skill${NC}: ${DIM}no change since $tag${NC}"
    fi
  fi

  # Compare what the guide builds to now with what the last guide release
  # published, built under the same version number: only content counts.
  tag=$(last_guide_tag)
  if [[ -z "$tag" ]]; then
    GUIDE_CHANGED=1
    echo -e "  ${BOLD}guide${NC}: no release yet"
    return
  fi
  GUIDE_TMP=$(mktemp -d)
  trap 'rm -rf "$GUIDE_TMP"' EXIT
  local tmp="$GUIDE_TMP"
  if ! gh release download "$tag" --repo LinklyAI/linkly-ai-skills --pattern 'guide-*.json' --dir "$tmp/old" > /dev/null 2>&1; then
    print_err "Could not download the $tag release to compare with"
    exit 1
  fi
  python3 "$ROOT_DIR/scripts/build-guide.py" --version "${tag#guide-v}" --out "$tmp/new" > /dev/null
  if files=$(python3 "$ROOT_DIR/scripts/guide-changes.py" "$tmp/old" "$tmp/new"); then
    echo -e "  ${BOLD}guide${NC}: ${DIM}same content as $tag${NC}"
  else
    GUIDE_CHANGED=1
    echo -e "  ${BOLD}guide${NC}: content differs from $tag"
    echo "$files" | sed 's/^/      /'
  fi
}

# Only what changed can be released: a release with the same content gives
# skill users an update prompt for nothing, and the guide a version number for
# nothing. A failed release workflow is re-run on its tag, not re-released.
choose_target() {
  print_step "Step 3: Choose What to Release"

  if [[ $SKILL_CHANGED -eq 0 && $GUIDE_CHANGED -eq 0 ]]; then
    echo "  Nothing changed since the last releases: nothing to release."
    exit 0
  fi

  local recommended=1 unchanged="${DIM}-- not available, no change${NC}"
  if [[ $SKILL_CHANGED -eq 1 && $GUIDE_CHANGED -eq 1 ]]; then
    recommended=3
  elif [[ $SKILL_CHANGED -eq 1 ]]; then
    recommended=2
  fi

  if [[ $GUIDE_CHANGED -eq 1 ]]; then
    echo "  1) guide only"
  else
    echo -e "  1) guide only   $unchanged"
  fi
  if [[ $SKILL_CHANGED -eq 1 ]]; then
    echo "  2) skill only   -- prompts every user to update the skill"
  else
    echo -e "  2) skill only   $unchanged"
  fi
  if [[ $recommended -eq 3 ]]; then
    echo "  3) both"
  else
    echo -e "  3) both         $unchanged"
  fi
  echo ""

  local choice
  read -r -p "  Select [Enter = $recommended]: " choice
  choice=${choice:-$recommended}
  case "$choice" in
    1) [[ $GUIDE_CHANGED -eq 1 ]] && TARGET=guide ;;
    2) [[ $SKILL_CHANGED -eq 1 ]] && TARGET=skill ;;
    3) [[ $recommended -eq 3 ]] && TARGET=both ;;
  esac
  if [[ -z "$TARGET" ]]; then
    print_err "Not available: $choice"
    exit 1
  fi
  print_ok "Releasing: $TARGET"
}

select_version() {
  print_step "Skill: Select Version"

  IFS='.' read -r major minor patch <<< "$CURRENT_VERSION"
  local patch_ver="$major.$minor.$((patch + 1))"
  local minor_ver="$major.$((minor + 1)).0"
  local major_ver="$((major + 1)).0.0"

  echo "  1) patch  -> $patch_ver"
  echo "  2) minor  -> $minor_ver"
  echo "  3) major  -> $major_ver"
  echo ""
  read -r -p "  Select [1-3]: " choice

  case "$choice" in
    1) NEW_VERSION="$patch_ver" ;;
    2) NEW_VERSION="$minor_ver" ;;
    3) NEW_VERSION="$major_ver" ;;
    *) print_err "Invalid choice"; exit 1 ;;
  esac

  print_ok "$CURRENT_VERSION -> $NEW_VERSION"
}

show_release_notes() {
  print_step "Skill: Release Notes"

  local last_tag notes
  last_tag=$(last_skill_tag)

  if [[ -n "$last_tag" ]]; then
    notes=$(git -C "$ROOT_DIR" log "${last_tag}..HEAD" --pretty=format:"- %s" --no-merges)
    echo -e "  ${DIM}Since $last_tag:${NC}"
  else
    notes=$(git -C "$ROOT_DIR" log --pretty=format:"- %s" --no-merges -20)
    echo -e "  ${DIM}All commits:${NC}"
  fi

  echo "$notes" | sed 's/^/  /'
}

# The version lives in three files. release.yml asserts all three agree with the
# tag, so any place missed here fails the release instead of shipping a mismatch.
update_version_in_files() {
  # README badge
  sed -i '' "s/version-$CURRENT_VERSION-blue/version-$NEW_VERSION-blue/" "$ROOT_DIR/README.md"
  # SKILL.md frontmatter and body marker, in the skill and its root copy. The
  # body marker is the authoritative one: some platforms strip frontmatter keys
  # they do not recognise, body text always travels with the file
  for skill in "$ROOT_DIR/skills/linkly-ai/SKILL.md" "$ROOT_DIR/SKILL.md"; do
    sed -i '' "s/^version: $CURRENT_VERSION$/version: $NEW_VERSION/" "$skill"
    sed -i '' "s/^linkly-ai-skill-version: $CURRENT_VERSION$/linkly-ai-skill-version: $NEW_VERSION/" "$skill"
  done
}

confirm_and_execute() {
  print_step "Skill: Confirm"
  echo -e "  Version : ${BOLD}$CURRENT_VERSION -> $NEW_VERSION${NC}"
  echo -e "  Tag     : v$NEW_VERSION"
  echo -e "  Actions : bump version -> commit -> tag -> push"
  echo -e "  Then    : release.yml packages, uploads to R2 and creates the GitHub Release"
  echo ""
  read -r -p "  Type 'yes' to release: " response
  if [[ "$response" != "yes" ]]; then
    echo "  Cancelled."
    exit 0
  fi

  # -- Bump version --
  echo ""
  echo -n "  Updating versions... "
  update_version_in_files
  # sed succeeds without a match: check the new version actually landed.
  if ! grep -q "badge/version-$NEW_VERSION-blue" "$ROOT_DIR/README.md" \
    || ! grep -qx "version: $NEW_VERSION" "$ROOT_DIR/skills/linkly-ai/SKILL.md" \
    || ! grep -qx "linkly-ai-skill-version: $NEW_VERSION" "$ROOT_DIR/skills/linkly-ai/SKILL.md" \
    || ! cmp -s "$ROOT_DIR/SKILL.md" "$ROOT_DIR/skills/linkly-ai/SKILL.md"; then
    echo -e "${RED}FAILED${NC}"
    print_err "The version was not updated everywhere; check README.md and both SKILL.md copies, then git checkout them"
    exit 1
  fi
  echo -e "${GREEN}OK${NC}"

  # -- Commit & Tag --
  echo -n "  Committing and tagging... "
  cd "$ROOT_DIR"
  git add README.md SKILL.md skills/linkly-ai/SKILL.md
  git commit -m "chore: release v$NEW_VERSION" > /dev/null
  git tag "v$NEW_VERSION"
  echo -e "${GREEN}OK${NC}"

  # -- Push --
  echo -n "  Pushing to origin... "
  if ! git push origin main 2>/dev/null; then
    echo -e "${RED}FAILED${NC}"
    echo ""
    echo "  Manual recovery:"
    echo "    git push origin main"
    echo "    git push origin v$NEW_VERSION"
    exit 1
  fi
  if ! git push origin "v$NEW_VERSION" 2>/dev/null; then
    echo -e "${RED}FAILED${NC}"
    echo ""
    echo "  Manual recovery:"
    echo "    git push origin v$NEW_VERSION"
    exit 1
  fi
  echo -e "${GREEN}OK${NC}"

  echo ""
  echo -e "  ${GREEN}${BOLD}Tagged v$NEW_VERSION${NC}"
  echo -e "  ${DIM}release.yml is now packaging and publishing it:${NC}"
  echo -e "  ${DIM}https://github.com/LinklyAI/linkly-ai-skills/actions${NC}"
}

release_guide() {
  print_step "Guide: Select Version"

  local tag current
  tag=$(last_guide_tag)
  current=${tag#guide-v}
  current=${current:-0.0.0}
  IFS='.' read -r major minor patch <<< "$current"
  echo "  1) patch  -> $major.$minor.$((patch + 1))   wording, fixes, new examples"
  echo "  2) minor  -> $major.$((minor + 1)).0   new sections or tools"
  echo "  3) major  -> $((major + 1)).0.0   reorganised sections, ids changed"
  echo ""
  local choice level
  read -r -p "  Select [1-3]: " choice
  case "$choice" in
    1) level="patch" ;;
    2) level="minor" ;;
    3) level="major" ;;
    *) print_err "Invalid choice"; exit 1 ;;
  esac

  print_step "Guide: Release Notes"
  local range=()
  [[ -n "$tag" ]] && range=("$tag..HEAD")
  git -C "$ROOT_DIR" log ${range[@]+"${range[@]}"} --pretty=format:"- %s" --no-merges -20 -- "${GUIDE_SOURCES[@]}" | sed 's/^/  /'
  echo ""
  echo -e "  ${DIM}Tag it after the features it describes have shipped: the gateway serves it within minutes.${NC}"
  echo ""

  bash "$ROOT_DIR/scripts/release-guide.sh" "$level"
}

# ============================================================================
# Main
# ============================================================================

echo ""
echo -e "${BOLD}Linkly AI Skills Release${NC}"
echo "────────────────────────"

check_workdir
detect_changes
choose_target
if [[ $TARGET == skill || $TARGET == both ]]; then
  select_version
  show_release_notes
  confirm_and_execute
fi
# After the skill, so the guide tag sits on the release commit.
if [[ $TARGET == guide || $TARGET == both ]]; then
  release_guide
fi
