#!/usr/bin/env bash
# Usage: save.sh --live|--dot "commit message"
# Rebuilds on top of the newest main and pushes. If someone else pushed first, it starts again, so no update is lost.
# Each changing picture is linked by the commit that made it. A new picture has a new address, so no browser shows an old copy.
set -euo pipefail
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for try in 1 2 3 4 5 6; do
  git fetch -q origin main
  git checkout -q -B main origin/main
  python3 scripts/build.py "$1"
  git add assets scripts/dots.json README.md
  git diff --cached --quiet || git commit -qm "$2"
  python3 - "$(git rev-parse HEAD)" $(git diff --name-only origin/main HEAD -- assets) <<'PY'
import pathlib, re, sys
sha, changed = sys.argv[1], sys.argv[2:]
page = pathlib.Path("README.md")
text = page.read_text(encoding="utf-8")
for f in ("assets/live-activity.svg", "assets/live-latest.svg", "assets/wall.svg"):
    if f in changed or f'src="{f}"' in text:
        text = re.sub(r'src="[^"]*' + re.escape(f) + '"', f'src="https://raw.githubusercontent.com/saiadithya-k/saiadithya-k/{sha}/{f}"', text)
page.write_text(text, encoding="utf-8")
PY
  git diff --quiet -- README.md || git commit -qm "Show the newest pictures" README.md
  if [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ]; then echo "Nothing new"; exit 0; fi
  if git push -q origin main; then echo "Updated"; exit 0; fi
  sleep $((try * 2))
done
echo "Could not push after 6 tries"; exit 1
