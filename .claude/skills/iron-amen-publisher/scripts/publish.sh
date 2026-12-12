#!/usr/bin/env bash
# Build, check, commit and push the Iron & Amen site, then wait for GitHub Pages.
# Usage: bash .claude/skills/iron-amen-publisher/scripts/publish.sh "Publish: <title>"
# Run from the repo root. Never commits secrets: refuses if anything looks like a credential.
set -euo pipefail
MSG="${1:-Update site}"
cd "$(git rev-parse --show-toplevel)"

git pull --ff-only --quiet || { echo "PULL FAILED: resolve before publishing"; exit 2; }

python3 _blog/build.py --check

# secret guard
SUSPECT=$(git ls-files -mo --exclude-standard | xargs -r grep -lEi 'DATAFORSEO_PASSWORD=[^.[:space:]"$]{6,}|BEGIN (RSA|OPENSSH) PRIVATE KEY|ghp_[A-Za-z0-9]{20,}' 2>/dev/null || true)
if [ -n "$SUSPECT" ]; then echo "REFUSED: possible credential in: $SUSPECT"; exit 3; fi

git add -A
if git diff --cached --quiet; then echo "Nothing to publish."; exit 0; fi
git commit -q -m "$MSG"
git -c push.negotiate=true push -q origin HEAD:main
SHA=$(git rev-parse HEAD)
echo "Pushed $SHA"

# Wait for the Pages build (needs gh with repo access; skipped if unavailable)
if command -v gh >/dev/null 2>&1; then
  for i in $(seq 1 30); do
    OUT=$(gh api repos/Anonflex/iron-and-amen-/pages/builds/latest --jq '.status + " " + .commit' 2>/dev/null || true)
    case "$OUT" in
      "built $SHA") echo "GitHub Pages: built $SHA"; exit 0;;
      errored*) echo "GitHub Pages build ERRORED: $OUT"; exit 4;;
      building*|queued*|"built "*) ;;
      *) echo "Can't read the Pages build status here (${OUT:0:80}). Verify the live URL with a web fetch."; exit 0;;
    esac
    sleep 10
  done
  echo "GitHub Pages status not confirmed yet (last: ${OUT:-unknown}). Verify the live URL before reporting."
else
  echo "gh not available: verify the live URL with a web fetch before reporting it as live."
fi
