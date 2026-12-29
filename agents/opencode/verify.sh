#!/bin/sh
# Verify the OpenCode install under `coder` against this repo (T-PIPE-01). Read-only on the host.
#   agents/opencode/verify.sh [ssh-alias]          (default: agora-coder-ts)
# Checks the pin (version, binary sha256, signer, symlink), the overlay files, the root-owned system policies,
# the update lock, the oMLX key's presence (never its value), the effective model list, and that no background
# service is running, Hermes's restricted key line in authorized_keys (agents/hermes/overlay/machines.yaml), the
# agora scripts in ~/.local/bin and the D22 git identity (from the gitignored overlay/config.local.yaml).
# Exits non-zero if any check fails.
set -eu
alias_=${1:-agora-coder-ts}
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/version.lock"
get() { sed -n "s/^$1=//p" "$lock"; }
sha() { shasum -a 256 "$1" | awk '{print $1}'; }

version=$(get version); binary=$(get binary); bsha=$(get binary_sha256); signer=$(get signer)
symlink=$(get symlink); config=$(get config)
cfg_sha=$(sha "$here/overlay/opencode.jsonc"); agents_sha=$(sha "$here/overlay/AGENTS.md")
summary_sha=$(sha "$here/overlay/bin/agora-run-summary"); attribute_sha=$(sha "$here/overlay/bin/agora-attribute")
referee_sha=$(sha "$here/overlay/bin/agora-referee")
# D22 git identity, from the gitignored overlay/config.local.yaml (personal values never in a committed file).
localcfg="$here/overlay/config.local.yaml"
lval() { sed -n "s/^  $1: \"\(.*\)\"\$/\1/p" "$localcfg" 2>/dev/null | head -1; }
git_name=$(lval user_name); git_email=$(lval user_email)
[ -n "$git_name" ] && [ -n "$git_email" ] || { echo "FAIL  overlay/config.local.yaml: git.user_name/user_email not found (see .example)"; exit 1; }
# System policies compared as parsed JSON, so whitespace from the operator's paste doesn't matter.
sys_json=$(python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])), sort_keys=True, separators=(",",":")))' \
  "$here/overlay/system-policies.json")
# Hermes's SSH machine key (T-PIPE-02): the single-quoted values in machines.yaml.
machines="$here/../hermes/overlay/machines.yaml"
mval() { sed -n "s/^  $1: '\(.*\)'\$/\1/p" "$machines" | head -1; }
hkey=$(mval public_key); hopts=$(mval authorized_keys_options)
[ -n "$hkey" ] && [ -n "$hopts" ] || { echo "FAIL  machines.yaml: public_key/authorized_keys_options not found"; exit 1; }

ssh -o BatchMode=yes "$alias_" "zsh -s -- '$version' '$binary' '$bsha' '$signer' '$symlink' '$config' '$cfg_sha' '$agents_sha' '$sys_json' '$hkey' '$hopts' '$summary_sha' '$attribute_sha' '$git_name' '$git_email' '$referee_sha'" <<'REMOTE'
version=$1 binary=$2 bsha=$3 signer=$4 symlink=$5 config=$6 cfg_sha=$7 agents_sha=$8 sys_json=$9 hkey=${10} hopts=${11} summary_sha=${12} attribute_sha=${13} git_name=${14} git_email=${15} referee_sha=${16}
sysfile="/Library/Application Support/opencode/opencode.json"
fail=0
ok()  { printf 'PASS  %s\n' "$1"; }
bad() { printf 'FAIL  %s%s\n' "$1" "${2:+ ($2)}"; fail=1; }
sha() { shasum -a 256 "$1" 2>/dev/null | awk '{print $1}'; }

# Pin
[ "$(sha "$binary")" = "$bsha" ] && ok "binary sha256 matches version.lock" || bad "binary sha256 matches version.lock" "got $(sha "$binary")"
v=$("$binary" --version </dev/null 2>&1 | tail -1)
[ "$v" = "opencode $version" ] && ok "reports $v" || bad "reports opencode $version" "got '$v'"
s=$(codesign -dv --verbose=2 "$binary" 2>&1 | sed -n 's/^Authority=//p' | head -1)
[ "$s" = "$signer" ] && ok "signed by $signer" || bad "signed by $signer" "got '$s'"
codesign --verify --strict "$binary" 2>/dev/null && ok "signature valid" || bad "signature valid"
[ "$(readlink "$symlink")" = "$binary" ] && ok "symlink $symlink → pinned binary" || bad "symlink → pinned binary" "points to '$(readlink "$symlink")'"

# Overlay
[ "$(sha "$config")" = "$cfg_sha" ] && ok "opencode.jsonc matches overlay" || bad "opencode.jsonc matches overlay" "drift"
[ "$(sha "$(dirname "$config")/AGENTS.md")" = "$agents_sha" ] && ok "AGENTS.md matches overlay" || bad "AGENTS.md matches overlay" "drift"
rs="$HOME/.local/bin/agora-run-summary"
[ -x "$rs" ] && [ "$(sha "$rs")" = "$summary_sha" ] && ok "agora-run-summary matches overlay (executable)" \
  || bad "agora-run-summary matches overlay (executable)" "missing, not executable or drift"
ra="$HOME/.local/bin/agora-attribute"
[ -x "$ra" ] && [ "$(sha "$ra")" = "$attribute_sha" ] && ok "agora-attribute matches overlay (executable)" \
  || bad "agora-attribute matches overlay (executable)" "missing, not executable or drift"
rf="$HOME/.local/bin/agora-referee"
[ -x "$rf" ] && [ "$(sha "$rf")" = "$referee_sha" ] && ok "agora-referee matches overlay (executable)" \
  || bad "agora-referee matches overlay (executable)" "missing, not executable or drift"
# D22: commits are authored as the operator; git must never make up an identity.
[ "$(git config --global user.name)" = "$git_name" ] && [ "$(git config --global user.email)" = "$git_email" ] \
  && ok "git identity matches config.local.yaml (D22)" || bad "git identity matches config.local.yaml (D22)" "differs or unset"
[ "$(git config --global --type=bool user.useConfigOnly)" = "true" ] && ok "git user.useConfigOnly true" || bad "git user.useConfigOnly true"
stray=$(ls "$(dirname "$config")" | grep -E '^(config\.json|opencode\.json)$' | tr '\n' ' ')
[ -z "$stray" ] && ok "no other global config file" || bad "no other global config file" "found: $stray"

# System policies (root-owned, so coder can't loosen them)
if [ -f "$sysfile" ]; then
  owner=$(stat -f %Su:%Sg "$sysfile"); mode=$(stat -f %Lp "$sysfile")
  [ "$owner" = "root:wheel" ] && [ "$mode" = "644" ] && ok "system policies root:wheel 644" || bad "system policies root:wheel 644" "$owner $mode"
  [ -w "$sysfile" ] || [ -w "$(dirname "$sysfile")" ] && bad "system policies not writable by coder" || ok "system policies not writable by coder"
  got=$(/usr/bin/python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])), sort_keys=True, separators=(",",":")))' "$sysfile" 2>&1)
  [ "$got" = "$sys_json" ] && ok "system policies match overlay" || bad "system policies match overlay" "drift"
else
  bad "system policies present" "$sysfile missing"
fi

# Update lock (config value is covered by the overlay hash)
grep -q '^export OPENCODE_DISABLE_AUTOUPDATE=1' ~/.zshenv && ok "OPENCODE_DISABLE_AUTOUPDATE=1 in ~/.zshenv" || bad "OPENCODE_DISABLE_AUTOUPDATE=1 in ~/.zshenv"
# A repo's CLAUDE.md speaks to Claude, not to OpenCode (a planning repo can say "never write code here").
[ "${OPENCODE_DISABLE_CLAUDE_CODE_PROMPT:-}" = 1 ] && ok "OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1 exported in zsh" || bad "OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1 exported in zsh"
[ ! -e ~/.opencode/bin/opencode ] && ok "no installer copy in ~/.opencode/bin" || bad "no installer copy in ~/.opencode/bin" "an upgrade may have run"

# oMLX key: present and exported, value never printed
kf=~/.config/agora/omlx.env
[ -f "$kf" ] && [ "$(stat -f %Lp "$kf")" = "600" ] && grep -q '^OMLX_API_KEY=.' "$kf" && ok "key file present, mode 600" || bad "key file present, mode 600"
[ -n "${OMLX_API_KEY:-}" ] && ok "OMLX_API_KEY exported in zsh" || bad "OMLX_API_KEY exported in zsh"

# Effective config: the only model is the local one (private server, so no service is started)
m=$("$binary" models --standalone </dev/null 2>&1 | tr '\n' ' ' | sed 's/ $//')
[ "$m" = "omlx/agora-main" ] && ok "only model: omlx/agora-main" || bad "only model: omlx/agora-main" "got '$m'"

# Hermes's key (SSH machine coder-local): exactly one line, with the full restriction set
ak=~/.ssh/authorized_keys
blob=$(printf '%s' "$hkey" | awk '{print $2}')
n=$(grep -c -F "$blob" "$ak" 2>/dev/null || true)
if [ "$n" = "1" ]; then
  line=$(grep -F "$blob" "$ak")
  [ "$line" = "$hopts $hkey" ] && ok "Hermes key in authorized_keys: one line, restricted as recorded" \
    || bad "Hermes key in authorized_keys restricted as recorded" "options or comment differ"
else
  bad "Hermes key in authorized_keys: exactly one line" "found ${n:-0}"
fi

# No background service left running
sleep 1
pgrep -u "$(id -un)" -f opencode >/dev/null && bad "no OpenCode process running" "$(pgrep -u "$(id -un)" -fl opencode | head -2 | tr '\n' ' ')" || ok "no OpenCode process running"

exit $fail
REMOTE
