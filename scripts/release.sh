#!/usr/bin/env bash
# Bump the collection version in galaxy.yml, commit, tag vX.Y.Z and push.
# Usage: scripts/release.sh [-n|--dry-run] [patch|minor|major]
set -euo pipefail

dry_run=0
bump=patch
for arg in "$@"; do
  case "$arg" in
    -n | --dry-run) dry_run=1 ;;
    patch | minor | major) bump=$arg ;;
    *) echo "Usage: $0 [-n|--dry-run] [patch|minor|major]" >&2; exit 2 ;;
  esac
done

cd "$(git rev-parse --show-toplevel)"

branch=$(git rev-parse --abbrev-ref HEAD)
if [[ "$branch" != main ]]; then
  echo "Error: release only from main (on $branch)" >&2
  exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
  echo "Error: working tree is not clean" >&2
  exit 1
fi

current=$(sed -n 's/^version: *//p' galaxy.yml)
if [[ ! "$current" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)$ ]]; then
  echo "Error: cannot parse version '$current' in galaxy.yml" >&2
  exit 1
fi
major=${BASH_REMATCH[1]} minor=${BASH_REMATCH[2]} patch=${BASH_REMATCH[3]}
case "$bump" in
  major) new="$((major + 1)).0.0" ;;
  minor) new="$major.$((minor + 1)).0" ;;
  patch) new="$major.$minor.$((patch + 1))" ;;
esac
tag="v$new"

if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
  echo "Error: tag $tag already exists" >&2
  exit 1
fi

echo "Version: $current -> $new (tag $tag)"
if ((dry_run)); then
  echo "Dry run: would edit galaxy.yml, commit, tag $tag and push origin main $tag"
  exit 0
fi

sed -i "s/^version: .*/version: $new/" galaxy.yml
git commit -q -am "galaxy version $new"
git tag "$tag"
git push origin main "$tag"
echo "Released $tag"
