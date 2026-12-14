#!/usr/bin/env bash
# Reproduce the README demo: citecheck from this checkout on four citations an agent might write about RFC 2606.
# One quote is real; one has a changed digit, one adds a "not", one is invented. Needs network (one fetch of rfc-editor.org).
# Writes transcript.txt and ran-at.txt; `python make_gif.py` turns the transcript into demo.gif (needs Pillow; renderer only).
set -u
cd "$(dirname "$0")"
SRC="$(cd ../../src && (pwd -W 2>/dev/null || pwd))"   # native path for Windows Python under git-bash
echo '$ citecheck agent-citations.json' > transcript.txt
PYTHONPATH="$SRC" python -m citecheck agent-citations.json >> transcript.txt 2>&1
echo "[exit $?]" >> transcript.txt
date -u +%Y-%m-%dT%H:%MZ > ran-at.txt
python --version >> ran-at.txt
echo "citecheck checkout $(git -C ../.. rev-parse --short HEAD), $(grep '^version' ../../pyproject.toml)" >> ran-at.txt
