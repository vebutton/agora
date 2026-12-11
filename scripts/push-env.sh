#!/bin/sh
# Deliver one secret from the ansible-vault store (.env.local) into an agent's
# env file on the LLM host, over SSH.
#
#   scripts/push-env.sh <VAR> <ssh-alias> <path-under-agent-home>
#   e.g. scripts/push-env.sh OMLX_API_KEY agora-hermes-ts .hermes/.env
#
# The value travels only through pipes: never in argv, a temp file on this
# machine, the environment or the output. On the host it replaces any existing
# `VAR=` line (others are kept) and the file stays mode 0600, written atomically.
# The vault password dialog (scripts/vault-pass.sh) is the operator's go-ahead.
set -eu

[ $# -eq 3 ] || { echo "usage: $0 <VAR> <ssh-alias> <path-under-agent-home>" >&2; exit 2; }
var=$1 host=$2 dest=$3

# The names are interpolated into the remote command, so allow only plain characters.
printf '%s\n' "$var"  | grep -Eq '^[A-Z_][A-Z0-9_]*$'      || { echo "bad VAR: $var" >&2; exit 2; }
printf '%s\n' "$host" | grep -Eq '^[A-Za-z0-9._@-]+$'      || { echo "bad ssh alias: $host" >&2; exit 2; }
printf '%s\n' "$dest" | grep -Eq '^[A-Za-z0-9._/-]+$'      || { echo "bad path: $dest" >&2; exit 2; }
case $dest in /*|*..*) echo "path must be relative to the agent's home, without ..: $dest" >&2; exit 2 ;; esac

repo=$(cd "$(dirname "$0")/.." && pwd)
export ANSIBLE_CONFIG="$repo/ansible.cfg"
cd "$repo"   # vault_password_file in ansible.cfg is relative to the repo root

# Extract the one value. A shell variable is not visible to other processes.
value=$(ansible-vault view .env.local | sed -n "s/^export $var=\"\\(.*\\)\"\$/\\1/p")
[ -n "$value" ] || { echo "$var not found (or empty) in .env.local" >&2; exit 1; }
case $value in *"
"*) echo "$var has more than one line; refusing" >&2; exit 1 ;; esac

# Runs on the host under /bin/sh: reads the value from stdin. No single quotes in here.
remote='set -eu
var=$1 f=$2
IFS= read -r val
umask 077
mkdir -p "$(dirname "$f")"
tmp="$f.push-env.$$"
trap "rm -f \"$tmp\"" EXIT
if [ -f "$f" ]; then grep -v "^$var=" "$f" > "$tmp" || true; else : > "$tmp"; fi
printf "%s=%s\n" "$var" "$val" >> "$tmp"
chmod 600 "$tmp"
mv "$tmp" "$f"
trap - EXIT
echo "$var written to ~/$f ($(grep -c "^$var=" "$f") line, mode $(stat -f %Lp "$f"))"'

printf '%s\n' "$value" | ssh -o BatchMode=yes "$host" "/bin/sh -c '$remote' push-env $var $dest"
