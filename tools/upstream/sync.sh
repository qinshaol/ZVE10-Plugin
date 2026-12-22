#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Developer-only source synchronization. Never installs or uploads camera code.
set -euo pipefail
upstream_url=https://github.com/nolan2628/ZVE10-Plugin.git
fork_url=https://github.com/qinshaol/ZVE10-Plugin.git
feature=feature/photo-studio
die() { echo "ERROR: $*" >&2; exit 1; }
usage() {
    echo "Usage: bash tools/upstream/sync.sh [check|merge]"
    echo "check: fetch upstream and report differences; merge: prepare a reviewed, tested local merge."
}
mode=${1:-check}
if [[ $# -gt 1 ]]; then usage; exit 2; fi
case "$mode" in check|merge) ;; -h|--help) usage; exit 0 ;; *) usage; exit 2 ;; esac
root=$(git rev-parse --show-toplevel) || die "Run in a full checkout of your fork."
cd "$root"
branch=$(git symbolic-ref --quiet --short HEAD) || die "Detached HEAD; switch to $feature."
[[ "$branch" == "$feature" ]] || die "Switch to $feature; main and other branches are protected."
for state in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer BISECT_START; do
    [[ ! -e "$(git rev-parse --git-path "$state")" ]] || die "Finish or abort the existing Git operation: $state."
done
[[ "$(git rev-parse --is-shallow-repository)" == false ]] || die "A full, non-shallow clone is required."
head=$(git rev-parse HEAD)
if [[ "$mode" == merge ]]; then
    [[ -z "$(git status --porcelain --untracked-files=all)" ]] || die "Commit or stash changes first."
    git fetch --no-tags --no-recurse-submodules "$fork_url" "refs/heads/$feature"
    published=$(git rev-parse --verify 'FETCH_HEAD^{commit}')
    [[ "$head" == "$published" ]] || die "Local HEAD differs from the published feature branch; sync/review it first."
fi

# Fetch the exact upstream ref without moving main, any local branch, or the worktree.
git fetch --no-tags --no-recurse-submodules "$upstream_url" refs/heads/main
target=$(git rev-parse --verify 'FETCH_HEAD^{commit}')
base=$(git merge-base "$head" "$target") || die "No shared upstream history."
echo "Local    $head"
echo "Upstream $target"
echo "Base     $base"
if git merge-base --is-ancestor "$target" "$head"; then
    echo "UP TO DATE: the current branch already contains upstream."
    exit 0
fi
echo "UPSTREAM CHANGES:"
git log --oneline "$head..$target"
git diff --stat "$base" "$target"
[[ "$mode" == merge ]] || exit 0

# Recheck after fetching, before touching the developer worktree.
[[ "$(git rev-parse HEAD)" == "$head" && -z "$(git status --porcelain --untracked-files=all)" ]] ||
    die "HEAD or worktree changed during fetch."
prepared=0
rollback() {
    if [[ "$prepared" == 1 && -e "$(git rev-parse --git-path MERGE_HEAD)" ]]; then
        echo "Aborting local merge; no changes pushed." >&2
        git merge --abort || echo "Merge abort failed; inspect Git status manually." >&2
    fi
}
trap rollback EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
prepared=1
if ! git -c merge.autoStash=false merge --no-ff --no-commit "$target"; then
    die "Merge conflict or merge failure. Review the conflicting paths before retrying."
fi
# Never assume the absence of text conflicts implies camera compatibility.
# Do not run automatically downloaded replacement test runners.
for runner in tools/coach/check.sh tools/live_lab/tests/check.sh; do
    [[ -f "$runner" ]] || die "Required developer regression runner missing: $runner."
    git diff --quiet "$head" -- "$runner" || die "Review changed test runner before executing: $runner."
    bash "$runner" || die "Regression tests failed: $runner."
done
git diff --cached --check || die "Merge contains whitespace errors."
prepared=0
echo "PASS: local host regressions. Merge is prepared, NOT committed, NOT pushed."
echo "Review: git diff --cached"
echo "After review: git commit"
echo "After compatibility review: git push origin HEAD:refs/heads/$feature"
echo "Camera compatibility, ARM build, and ABI verification are separate requirements."
