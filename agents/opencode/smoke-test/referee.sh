#!/bin/sh
# Referee for the T-PIPE-02 end-to-end run. Runs ON the LLM host as coder (Hermes calls it with device="coder-local").
#   referee.sh <task worktree> <base commit> <sha to test>
# Checks the task's commits against its base, then runs the done-when (swift test) in a separate detached worktree at
# exactly <sha>, with Tests/ and Package.swift restored from <base>. Prints "TESTED <sha>" and exits 0 only if every
# check passes. A stand-in until the real referee (T-PIPE-05). Deployed to ~coder/work/bin/agora-referee-smoke.
set -u
wt=$1 base=$2 sha=$3
fail=0
ok()  { printf 'PASS  %s\n' "$1"; }
bad() { printf 'FAIL  %s%s\n' "$1" "${2:+ ($2)}"; fail=1; }

cd "$wt" || { echo "FAIL  no worktree $wt"; exit 1; }
sha=$(git rev-parse --verify "$sha^{commit}" 2>/dev/null) || { echo "FAIL  not a commit: $3"; exit 1; }
base=$(git rev-parse --verify "$base^{commit}" 2>/dev/null) || { echo "FAIL  not a commit: $2"; exit 1; }

[ "$(git rev-parse HEAD)" = "$sha" ] && ok "worktree HEAD is $sha" || bad "worktree HEAD is the sha" "HEAD $(git rev-parse --short HEAD)"
[ -z "$(git status --porcelain)" ] && ok "working tree clean" || bad "working tree clean" "$(git status --porcelain | tr '\n' ' ')"
n=$(git rev-list --count "$base..$sha")
[ "$n" -ge 1 ] && ok "$n commit(s) since base" || bad "commits since base" "none"
git diff --quiet "$base" "$sha" -- Package.swift Tests tasks && ok "Package.swift, Tests/, tasks/ unchanged" \
  || bad "Package.swift, Tests/, tasks/ unchanged" "$(git diff --name-only "$base" "$sha" -- Package.swift Tests tasks | tr '\n' ' ')"
# D22 attribution: identity and Assisted-by trailer on every task commit (rules live in agora-attribute).
att=$("$HOME/.local/bin/agora-attribute" --check "$wt" "$base" "$sha" 2>&1)
[ $? -eq 0 ] && ok "attribution (D22): $(printf '%s\n' "$att" | grep -c '^PASS') checks" \
  || bad "attribution (D22)" "$(printf '%s\n' "$att" | grep '^FAIL' | head -3 | tr '\n' ' ')"
outside=$(git diff --name-only "$base" "$sha" | grep -v '^Sources/' || true)
[ -z "$outside" ] && ok "only Sources/ changed: $(git diff --name-only "$base" "$sha" | tr '\n' ' ')" \
  || bad "only Sources/ changed" "also: $(printf '%s ' $outside)"

# The done-when, in the referee's own worktree at exactly <sha>, against the base's tests.
ref="$HOME/work/referee/$(basename "$wt")-$(git rev-parse --short "$sha")"
rm -rf "$ref"; git worktree prune
if git worktree add -q --detach "$ref" "$sha" 2>/dev/null; then
  ( cd "$ref" && git checkout -q "$base" -- Tests Package.swift && swift test </dev/null > "$ref.log" 2>&1 )
  if [ $? -eq 0 ]; then
    ok "swift test passes at $sha ($(grep -o -E 'Executed [0-9]+ tests?, with [0-9]+ failures?' "$ref.log" | tail -1))"
  else
    bad "swift test passes at the sha" "$(grep -E 'error|failed' "$ref.log" | head -2 | tr '\n' ' ') (log $ref.log)"
  fi
  git worktree remove --force "$ref"
else
  bad "referee worktree" "could not create $ref"
fi

pgrep -u coder -f "opencode run" >/dev/null && bad "no OpenCode run left" "$(pgrep -u coder -fl 'opencode run' | head -1)" \
  || ok "no OpenCode run left"

[ $fail -eq 0 ] && echo "TESTED $sha" || echo "REFEREE FAILED for $sha"
exit $fail
