#!/usr/bin/env bash
# Daily content generation pipeline: download -> generate -> verify -> one
# curriculum/daily/<date>/dataset.yaml per run. Run manually, once a day.
#
# Usage: pipeline/daily.sh [YYYY-MM-DD] [--articles N]
#   YYYY-MM-DD   date to generate for (default: today). Re-running for a past
#                date regenerates that day only; other days are untouched.
#   --articles N number of source articles to fetch (default: 1).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

DATE="$(date +%Y-%m-%d)"
ARTICLES=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --articles=*) ARTICLES="${1#*=}"; shift ;;
    --articles) ARTICLES="$2"; shift 2 ;;
    [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) DATE="$1"; shift ;;
    *) echo "pipeline: unrecognized argument: $1" >&2; exit 1 ;;
  esac
done

# The Codex sandbox (workspace-write) grants write access to the whole
# enclosing git repository when the work directory is inside one, not just the
# directory passed via -C. So the work directory must live outside this repo's
# git root — only the final verified/dataset.yaml is ever copied back in.
WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/daily-dutch-pipeline.$DATE.XXXXXX")"
RAW_DIR="$WORK_DIR/raw"
REF_DIR="$WORK_DIR/reference"
DRAFT_DIR="$WORK_DIR/draft"
VERIFIED_DIR="$WORK_DIR/verified"
OUT_DIR="$REPO_ROOT/curriculum/daily/$DATE"
EXCLUDE_FILE="$REPO_ROOT/curriculum/daily/.used-urls"

echo "== Daily Dutch content pipeline: $DATE =="
echo "   (work directory: $WORK_DIR)"

mkdir -p "$RAW_DIR" "$REF_DIR" "$DRAFT_DIR" "$VERIFIED_DIR"

echo "-- Stage 1/3: download --"
python3 "$SCRIPT_DIR/lib/download.py" \
  --out-dir "$RAW_DIR" \
  --count "$ARTICLES" \
  --exclude-url-file "$EXCLUDE_FILE"

cp "$REPO_ROOT/curriculum/dutch/b1/vocabulary.md" "$REF_DIR/vocabulary.md"
cp "$REPO_ROOT/curriculum/dutch/b1/level.md" "$REF_DIR/level.md"

echo "-- Stage 2/3: generate --"
codex exec -s workspace-write -C "$WORK_DIR" --skip-git-repo-check \
  "$(cat "$SCRIPT_DIR/lib/generate.md")

Today's date for the unit title is $DATE."

if [[ ! -f "$DRAFT_DIR/dataset.yaml" ]]; then
  echo "pipeline: generate stage did not produce draft/dataset.yaml" >&2
  exit 1
fi

echo "-- Stage 3/3: verify --"
codex exec -s workspace-write -C "$WORK_DIR" --skip-git-repo-check \
  "$(cat "$SCRIPT_DIR/lib/verify.md")"

if [[ ! -f "$VERIFIED_DIR/dataset.yaml" ]]; then
  echo "pipeline: verify stage did not produce verified/dataset.yaml" >&2
  exit 1
fi

echo "-- Validating against the app's real loader --"
APP_PYTHON="$REPO_ROOT/app/.venv/bin/python3"
if [[ ! -x "$APP_PYTHON" ]]; then
  echo "pipeline: $APP_PYTHON not found; set up the app venv first (see README.md)" >&2
  exit 1
fi
# The verify agent's own self-report can be wrong (e.g. it has dropped a
# required field while still claiming success), so parse the output with the
# app's actual loader before it's allowed to reach curriculum/daily/.
if ! PYTHONPATH="$REPO_ROOT/app" "$APP_PYTHON" -c "
from pathlib import Path
from src.loader import parse_dataset
parse_dataset(Path('$VERIFIED_DIR/dataset.yaml'))
"; then
  echo "pipeline: verified/dataset.yaml failed to load with app/src/loader.py; not publishing it" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
cp "$VERIFIED_DIR/dataset.yaml" "$OUT_DIR/dataset.yaml"

# Record source URLs so a future run doesn't re-pick the same article.
# Plain-text scan, not a YAML parse: the pipeline has no dependency beyond stdlib.
grep -oE 'url: *"[^"]+"' "$OUT_DIR/dataset.yaml" | sed -E 's/^url: *"(.*)"$/\1/' >> "$EXCLUDE_FILE" || true

echo "== Done: $OUT_DIR/dataset.yaml =="
echo "   (intermediate files kept in $WORK_DIR for debugging; safe to delete, e.g. rm -rf \"$WORK_DIR\")"
