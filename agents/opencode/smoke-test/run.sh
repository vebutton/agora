#!/bin/sh
# OpenCode smoke test (T-PIPE-01). Runs from the operator's machine; the work happens on the LLM host as `coder`.
#   agents/opencode/smoke-test/run.sh [ssh-alias]     (default: agora-coder-ts)
# Copies fixture/ into a fresh git repo under ~coder/agora/smoke/<ts>/, then remote.sh asks OpenCode to do the
# task and referees the result. Exits non-zero if any check fails. Read-only for everything outside that folder.
set -eu
alias_=${1:-agora-coder-ts}
here=$(cd "$(dirname "$0")" && pwd)
ts=$(date +%Y%m%d-%H%M%S)
base="agora/smoke/$ts"

ssh -o BatchMode=yes "$alias_" "mkdir -p $base/ws $base/golden $base/logs"
COPYFILE_DISABLE=1 tar -C "$here/fixture" -cf - . | ssh -o BatchMode=yes "$alias_" "tar -xf - -C $base/ws"
ssh -o BatchMode=yes "$alias_" "bash -s -- $base" < "$here/remote.sh"
