#!/bin/sh
# Test agora-referee (this repo's copy) on the LLM host with throwaway repos: agents/opencode/smoke-test/referee-test.sh [alias]
# Each case is a small Swift repo with one good or bad task commit; the expected check must decide it. No OpenCode run.
# Everything lives in a temp folder under ~coder, removed at the end. Cases run four at a time (about a minute).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ssh -o BatchMode=yes "${1:-agora-coder-ts}" 'd=$(mktemp -d "$HOME/agora-reftest.XXXXXX") && cat > "$d/agora-referee" && chmod +x "$d/agora-referee" && echo "$d"' \
  < "$here/../overlay/bin/agora-referee" > /tmp/agora-reftest.$$
dir=$(cat /tmp/agora-reftest.$$); rm -f /tmp/agora-reftest.$$
ssh -o BatchMode=yes "${1:-agora-coder-ts}" "sh -s -- '$dir'" <<'REMOTE'
top=$1; tag=$(basename "$top" | tr . -)
case "$top" in "$HOME"/agora-reftest.*) ;; *) echo "bad dir $top"; exit 1;; esac
trap 'rm -rf "$top" "$HOME/work/referee/$tag"-*' EXIT
pkg() { printf '// swift-tools-version:6.0\nimport PackageDescription\nlet package = Package(name: "K", targets: [.target(name: "K")%s])\n' "$1"; }
T=', .testTarget(name: "KTests", dependencies: ["K"])'
T2="$T"', .testTarget(name: "MoreTests", dependencies: ["K"])'
xc() { printf 'import XCTest\n@testable import K\nfinal class %s: XCTestCase { func test%s() { XCTAssertEqual(k, %s) } }\n' "$1" "$1" "$2"; }
code() { mkdir -p Sources/K Tests/KTests; echo 'public let k = 1' > Sources/K/K.swift; pkg "$T" > Package.swift; xc A 1 > Tests/KTests/A.swift; }
one() {  # <case> <expected: TESTED or the text of the FAIL line>
  w="$top/$tag-$1"; mkdir "$w"; cd "$w" || return
  git init -q -b main .; echo '# rules' > CLAUDE.md
  case $1 in empty*|notests|subdir|nopkg) ;; *) code;; esac
  git add -A; git commit -qm base; base=$(git rev-parse HEAD)
  m='Assisted-by: OpenCode 2.6.4:TestModel'
  case $1 in
    empty) code;;
    emptyfail) code; xc A 2 > Tests/KTests/A.swift;;
    notests) code; rm -rf Tests; pkg '' > Package.swift;;
    nopkg) echo hi > notes.txt;;
    subdir) mkdir Pad; cd Pad; code; cd ..;;
    addtests) mkdir -p Tests/MoreTests; xc B 1 > Tests/MoreTests/B.swift; pkg "$T2" > Package.swift;;
    modtest) xc A 1 > Tests/KTests/A.swift; echo '// weaker' >> Tests/KTests/A.swift;;
    deltest) xc B 1 > Tests/KTests/B.swift; rm Tests/KTests/A.swift;;
    movetest) git mv Tests/KTests/A.swift Tests/KTests/B.swift;;
    droptarget) mkdir -p Tests/MoreTests; xc B 1 > Tests/MoreTests/B.swift
      pkg ', .testTarget(name: "MoreTests", dependencies: ["K"])' > Package.swift;;
    claudemd) echo 'edited' >> CLAUDE.md; echo '// x' >> Sources/K/K.swift;;
    junk) mkdir -p .build; echo x > .build/x;;
    notrailer) echo '// x' >> Sources/K/K.swift; m='no trailer here';;
  esac
  git add -A -f; git commit -qm "task

$m"
  "$top/agora-referee" "$w" "$base" HEAD > "$top/$1.out" 2>&1; rc=$?
  if [ "$2" = TESTED ]; then
    [ $rc -eq 0 ] && grep -q "^TESTED $(git rev-parse HEAD)" "$top/$1.out" && ! grep -q '^FAIL' "$top/$1.out"
  else
    [ $rc -ne 0 ] && ! grep -q '^TESTED' "$top/$1.out" && grep -q "^FAIL  $2" "$top/$1.out"
  fi && echo "PASS  $1 → $2" || { echo "FAIL  $1: expected $2"; sed 's/^/      /' "$top/$1.out"; }
  [ -z "$(git worktree list | sed 1d)" ] || echo "FAIL  $1: referee worktree left behind"
}
{ one empty TESTED & one addtests TESTED & one subdir TESTED & one emptyfail 'swift test passes' & wait
  one notests 'tests present' & one nopkg 'a Swift package' & one modtest 'no existing test file' & one deltest 'no existing test file' & wait
  one movetest 'no existing test file' & one droptarget 'every test from base' & one claudemd 'planning files' & one junk 'no build output' & wait
  one notrailer 'attribution' & wait; } > "$top/results" 2>&1
cat "$top/results"; echo "-- sample output (empty repo)"; cat "$top/empty.out"
[ "$(grep -c '^PASS' "$top/results")" = 13 ] && ! grep -q '^FAIL' "$top/results"
REMOTE
