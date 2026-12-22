#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
flags=(-std=c11 -Wall -Wextra -pedantic -Werror -I. -Itests -I../../include)
gcc "${flags[@]}" marker.c test_marker.c -o "$tmp/core"
"$tmp/core"
for flag in 0 1; do
 gcc "${flags[@]}" -DZVP_FEAT_VIDEO_META=1 -DZVP_LIVE_LAB=$flag \
     ../../src/zvp_video_meta.c tests/integration.c marker.c live_capture.c -o "$tmp/mock"
 "$tmp/mock" > "$tmp/C0001.JSN"
 python3 -m json.tool "$tmp/C0001.JSN" >/dev/null
 echo "PASS: metadata adapter, feature=$flag"
done
if test -f tests/export.py; then python3 tests/export.py "$tmp"; fi
