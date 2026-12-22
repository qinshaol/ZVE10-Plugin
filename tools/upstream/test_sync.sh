#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Isolated repositories: no network or writes to the actual user repository.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
up="$tmp/upstream.git"
fork="$tmp/fork.git"
seed="$tmp/seed"
dev="$tmp/dev"
git init --bare -q --initial-branch=main "$up"
git clone -q "$up" "$seed" 2>/dev/null
identity() {
    git -C "$1" config user.name "Sync regression"
    git -C "$1" config user.email "sync@example.invalid"
    git -C "$1" config commit.gpgsign false
}
identity "$seed"
mkdir -p "$seed/tools/"{upstream,coach,live_lab/tests}
cp "$here/sync.sh" "$seed/tools/upstream/sync.sh"
cat > "$seed/tools/coach/check.sh" <<'RUNNER'
#!/usr/bin/env bash
test -f custom.txt && test ! -e fail-regressions
RUNNER
cp "$seed/tools/coach/check.sh" "$seed/tools/live_lab/tests/check.sh"
echo base > "$seed/shared.txt"
git -C "$seed" add .
git -C "$seed" commit -qm base
git -C "$seed" push -q origin main
git clone -q --bare "$up" "$fork"
git clone -q "$fork" "$dev"
identity "$dev"
git -C "$dev" config "url.file://$up.insteadOf" https://github.com/nolan2628/ZVE10-Plugin.git
git -C "$dev" config "url.file://$fork.insteadOf" https://github.com/qinshaol/ZVE10-Plugin.git
original_main=$(git -C "$dev" rev-parse main)
git -C "$dev" switch -qc feature/photo-studio
echo custom > "$dev/custom.txt"
git -C "$dev" add custom.txt
git -C "$dev" commit -qm customization
git -C "$dev" push -q -u origin feature/photo-studio
run() { (cd "$dev" && bash tools/upstream/sync.sh "$@") >"$tmp/result" 2>&1; }
must_pass() { run "$@" || { cat "$tmp/result"; exit 1; }; }
must_fail() {
    if run "${@:1:1}"; then cat "$tmp/result"; echo "Unexpected success"; exit 1; fi
    grep -F "$2" "$tmp/result" >/dev/null || { cat "$tmp/result"; exit 1; }
}
clean() { test -z "$(git -C "$dev" status --porcelain)"; test ! -e "$dev/.git/MERGE_HEAD"; }
push_upstream() { git -C "$seed" add -A; git -C "$seed" commit -qm "$1"; git -C "$seed" push -q origin main; }
head_before=$(git -C "$dev" rev-parse HEAD)
must_pass check
grep -q 'UP TO DATE' "$tmp/result"
clean
echo upstream > "$seed/new.txt"
push_upstream 'upstream change'
must_pass check
grep -q 'UPSTREAM CHANGES' "$tmp/result"
test "$(git -C "$dev" rev-parse HEAD)" = "$head_before"
clean
must_pass merge
grep -q 'NOT committed, NOT pushed' "$tmp/result"
target=$(git -C "$seed" rev-parse HEAD)
test "$(git -C "$dev" rev-parse MERGE_HEAD)" = "$target"
test -f "$dev/custom.txt" && test -f "$dev/new.txt"
test "$(git --git-dir="$fork" rev-parse refs/heads/feature/photo-studio)" = "$head_before"
git -C "$dev" commit -qm 'merge upstream'
git -C "$dev" push -q origin feature/photo-studio
test "$(git -C "$dev" rev-parse HEAD^2)" = "$target"
must_pass check
clean
echo 'PASS: up-to-date, check-only, two-parent merge, no automatic commit/push'
touch "$dev/untracked"
must_fail merge 'Commit or stash changes first'
rm "$dev/untracked"
git -C "$dev" switch -q main
must_fail check 'other branches are protected'
git -C "$dev" switch -q feature/photo-studio
touch "$seed/fail-regressions"
push_upstream 'test failure'
must_fail merge 'Regression tests failed'
clean
test ! -e "$dev/fail-regressions"
rm "$seed/fail-regressions"
push_upstream 'fix test failure'
must_pass merge
git -C "$dev" commit -qm 'merge fixed upstream'
git -C "$dev" push -q origin feature/photo-studio
echo 'PASS: dirty worktree and main protected, failed tests abort'
echo upstream-edit > "$seed/shared.txt"
push_upstream 'conflicting upstream change'
echo custom-edit > "$dev/shared.txt"
git -C "$dev" add shared.txt
git -C "$dev" commit -qm 'conflicting customization'
git -C "$dev" push -q origin feature/photo-studio
must_fail merge 'Merge conflict or merge failure'
clean
grep -q custom-edit "$dev/shared.txt"
test "$(git -C "$dev" rev-parse main)" = "$original_main"
test "$(git --git-dir="$fork" rev-parse refs/heads/main)" = "$original_main"
echo 'PASS: merge conflict rolls back, both main branches unchanged'
