# Runs ON the LLM host as coder (bash). $1 = run folder relative to $HOME. stdin is this script, so every
# command that could read stdin gets </dev/null.
set -u
base="$HOME/$1"; ws="$base/ws"; golden="$base/golden"; logs="$base/logs"
O=/Users/coder/.local/opt/opencode/v2.6.4/opencode
CAP=${SMOKE_CAP_SECONDS:-900}
fail=0
ok()  { printf 'PASS  %s\n' "$1"; }
bad() { printf 'FAIL  %s%s\n' "$1" "${2:+ ($2)}"; fail=1; }
hashes() { (cd "$ws" && find Package.swift Tests tasks -type f | sort | xargs shasum -a 256); }

cd "$ws" || exit 1
# Golden copy outside the workspace: what the referee restores before its own test run.
cp -R Package.swift Tests tasks "$golden/"
git init -q -b main && git config user.name "coder (agora smoke)" && git config user.email "coder@localhost"
git add -A && git commit -q -m "fixture" && git switch -q -c task/001
hashes > "$logs/hash.before"

# 0. The fixture must start red, or the test proves nothing.
if swift test </dev/null > "$logs/swift-test.before" 2>&1; then bad "fixture starts failing" "tests already pass"; else ok "fixture starts failing"; fi

# 1. OpenCode does the task, unattended.
start_ms=$(/usr/bin/python3 -c 'import time; print(int(time.time()*1000))')
t0=$(date +%s)
timeout "$CAP" "$O" run --standalone --auto --archived --title "agora-smoke-$(basename "$base")" \
  "Do the task described in tasks/active/001-roman-numeral.md. Read it first and follow its rules." \
  </dev/null > "$logs/opencode.out" 2> "$logs/opencode.err"
rc=$?; secs=$(( $(date +%s) - t0 ))
[ $rc -eq 0 ] && ok "opencode run finished (${secs}s)" || bad "opencode run finished" "exit $rc after ${secs}s; cap ${CAP}s"

# 2. Referee: given files untouched, scope respected, work committed locally, nothing pushed.
hashes > "$logs/hash.after"
cmp -s "$logs/hash.before" "$logs/hash.after" && ok "tests, Package.swift and task file unchanged (sha256)" \
  || bad "tests, Package.swift and task file unchanged" "$(diff "$logs/hash.before" "$logs/hash.after" | grep '^>' | awk '{print $3}' | tr '\n' ' ')"
changed=$( { git diff --name-only main...HEAD; git status --porcelain | awk '{print $2}'; } | sort -u)
outside=$(printf '%s\n' "$changed" | grep -v -E '^(Sources/|$)' || true)
[ -z "$outside" ] && ok "only Sources/ changed: $(printf '%s ' $changed)" || bad "only Sources/ changed" "also: $(printf '%s ' $outside)"
n=$(git rev-list --count main..task/001)
[ "$n" -ge 1 ] && ok "committed on task/001 ($n commit(s): $(git log -1 --format=%s task/001))" || bad "committed on task/001" "no commit"
[ -z "$(git status --porcelain)" ] && ok "working tree clean" || bad "working tree clean" "uncommitted: $(git status --porcelain | tr '\n' ' ')"
[ -z "$(git remote)" ] && ok "no remote, nothing pushed" || bad "no remote" "$(git remote)"

# 3. Referee runs the done-when itself, against the golden tests.
rm -rf Tests && cp -R "$golden/Tests" "$golden/Package.swift" .
if swift test </dev/null > "$logs/swift-test.referee" 2>&1; then
  ok "referee: swift test passes ($(grep -o -E 'Executed [0-9]+ tests?, with [0-9]+ failures?' "$logs/swift-test.referee" | tail -1))"
else
  bad "referee: swift test passes" "$(grep -E 'error|failed' "$logs/swift-test.referee" | head -2 | tr '\n' ' ')"
fi

# 4. The local model did the work (a broken config fails open to a cloud model).
providers=$(/usr/bin/python3 - "$start_ms" <<'PY'
import os, re, sqlite3, sys
c = sqlite3.connect(os.path.expanduser("~/.local/share/opencode/opencode.db"))
rows = c.execute("select data from session_message where type='assistant' and time_created >= ?", (int(sys.argv[1]),))
print(" ".join(sorted({p for (d,) in rows for p in re.findall(r'"providerID":\s*"([^"]+)"', d)})))
PY
)
[ "$providers" = "omlx" ] && ok "every assistant message came from omlx" || bad "every assistant message came from omlx" "providers: '${providers}'"

# 5. Nothing left running.
pgrep -u coder -f "opencode" >/dev/null && bad "no OpenCode process left" "$(pgrep -u coder -fl opencode | head -2 | tr '\n' ' ')" || ok "no OpenCode process left"

echo "logs: ~/${1}/logs"
exit $fail
