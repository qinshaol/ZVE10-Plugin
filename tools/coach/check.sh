#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for src in test.c test_page.c; do
    cc -std=c11 -pedantic -Wall -Wextra -Werror "$src" -o "$tmp/test"
    "$tmp/test"
done
node test_guide.js
