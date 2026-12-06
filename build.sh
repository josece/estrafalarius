#!/bin/bash
# Build the static site (Hugo + Pagefind search index).
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/tag_video_posts.py
rm -rf public
hugo --gc
if command -v pagefind >/dev/null 2>&1; then
  pagefind --site public --force-language es
else
  npx --yes pagefind --site public --force-language es
fi
echo "Done: public/ (open it, or run: python3 -m http.server -d public 1313)"
