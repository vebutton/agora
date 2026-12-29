"""Hermes overlay: plan, apply and verify agora's config on the LLM host.

    uv run python -m agora.hermes_overlay plan     # show what apply would change
    uv run python -m agora.hermes_overlay apply    # write it (atomic, with a backup on the host)
    uv run python -m agora.hermes_overlay verify   # exit 1 on any drift
    uv run python -m agora.hermes_overlay snapshot-bundled  # after an upgrade: re-record bundled plugins

Runs on the operator's machine and talks to the host over SSH as `hermes`.
Everything executed on the host is plain /bin/sh. Hermes itself is never
called to change config (no `hermes config set`, never `hermes doctor --fix`).
Hermes-specific on purpose (D18): generalise when a second agent needs it.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import io
import json
import shlex
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

REPO = Path(__file__).resolve().parents[2]
AGENT_DIR = REPO / "agents" / "hermes"
OVERLAY = AGENT_DIR / "overlay" / "config.yaml"
# Gitignored, optional: host-specific values that must not be committed (the repo is public),
# e.g. the tailnet hostname in webapp.public_url. Merged over OVERLAY; see config.local.yaml.example.
OVERLAY_LOCAL = AGENT_DIR / "overlay" / "config.local.yaml"
INVENTORY = AGENT_DIR / "overlay" / "inventory.yaml"
VERSION_LOCK = AGENT_DIR / "version.lock"
GH_LOCK = AGENT_DIR / "tools" / "gh.lock"

HOST = "agora-hermes-ts"
HERMES_BIN = "/Users/hermes/.local/bin/hermes"  # always the full path (notes.md)
REMOTE_CONFIG = ".hermes/config.yaml"  # relative to the hermes account's home
KEEP_BACKUPS = 5

# Whole files the overlay owns: overlay file -> path under the hermes home (written mode 600).
MANAGED_FILES = {
    "SOUL.md": ".hermes/SOUL.md",
    # agora's own skill for driving OpenCode on coder-local (T-PIPE-02); a name upstream doesn't use.
    "skills/agora-opencode/SKILL.md": ".hermes/skills/autonomous-ai-agents/agora-opencode/SKILL.md",
    # agora's own skill for taking work from Plane and reporting back (T-PIPE-04, D23).
    "skills/agora-plane/SKILL.md": ".hermes/skills/autonomous-ai-agents/agora-plane/SKILL.md",
    # Which projects it works on: gitignored (ids and names; the repo is public), see projects.md.example.
    "skills/agora-plane/references/projects.md": ".hermes/skills/autonomous-ai-agents/agora-plane/references/projects.md",
    # Host alias for git fetches from coder into Hermes's bare clones (T-PIPE-02 git handoff); whole file.
    "ssh/config": ".ssh/config",
}

# Root-owned marker that makes every Hermes update path refuse (CLI, dashboard, /update in chat).
# Created by the operator (admin step); the agent can't remove it. See notes.md.
UPDATE_MARKER = "/etc/hermes/image-provenance.json"

# The gateway's LaunchDaemon (T-HERMES-04): installed copy must match the repo.
DAEMON_PLIST = "/Library/LaunchDaemons/com.agora.hermes-gateway.plist"
DAEMON_SOURCE = AGENT_DIR / "launchd" / "com.agora.hermes-gateway.plist"
# The plist runs agora's launch wrapper (hold file for stop/start without admin, T-HERMES-08) and puts
# Node on PATH through a symlink the upgrade routine retargets. Paths relative to the hermes home.
WRAPPER_SOURCE = AGENT_DIR / "launchd" / "gateway-launch.sh"
WRAPPER_REMOTE = "agora/bin/gateway-launch"
NODE_LINK = "agora/node"
GATEWAY_HOLD = "agora/gateway.hold"


# --- YAML ----------------------------------------------------------------------

def round_trip_yaml() -> YAML:
    """Comment- and quote-preserving YAML matching Hermes's own layout."""
    y = YAML()
    y.preserve_quotes = True
    y.indent(mapping=2, sequence=4, offset=2)
    y.width = 4096
    return y


def load_plain(path: Path) -> Any:
    return YAML(typ="safe").load(path.read_text())


def load_overlay() -> dict:
    """OVERLAY with OVERLAY_LOCAL (when present) merged over it."""
    overlay = load_plain(OVERLAY)
    if OVERLAY_LOCAL.exists():
        merge(overlay, load_plain(OVERLAY_LOCAL) or {})
    return overlay


def dump(data: Any) -> str:
    buf = io.StringIO()
    round_trip_yaml().dump(data, buf)
    return buf.getvalue()


# --- Pure logic (tested) -------------------------------------------------------

def merge(live: Any, overlay: dict) -> None:
    """Deep-merge overlay into live in place. Dicts merge; everything else replaces."""
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(live.get(key), dict):
            merge(live[key], value)
        elif isinstance(value, list) and isinstance(live.get(key), list) and list(live[key]) == value:
            continue  # unchanged: replacing it would drop the comments ruamel attaches to its last item
        else:
            live[key] = copy.deepcopy(value)


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b  # True must not pass for 1
    if isinstance(a, list) and isinstance(b, list):
        if all(isinstance(x, str) for x in a + b):
            return sorted(a) == sorted(b)  # name lists: order is not meaningful
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def drift(live: Any, overlay: dict, path: str = "") -> list[str]:
    """Every overlay leaf that is missing from live or holds a different value."""
    problems: list[str] = []
    for key, want in overlay.items():
        where = f"{path}.{key}" if path else str(key)
        if not isinstance(live, dict) or key not in live:
            problems.append(f"MISSING  {where}")
        elif isinstance(want, dict):
            if isinstance(live[key], dict):
                problems += drift(live[key], want, where)
            else:
                problems.append(f"DIFFERS  {where}: expected a mapping, found {live[key]!r}")
        elif not _same(live[key], want):
            problems.append(f"DIFFERS  {where}: expected {want!r}, found {live[key]!r}")
    return problems


def unlisted(installed: set[str], *lists: list[str]) -> list[str]:
    known = set().union(*map(set, lists))
    return sorted(installed - known)


def plugin_states(entries: list[dict]) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Split `hermes plugins list --json` into (bundled, other) name->status maps.
    A name listed twice (one backend registered for two capabilities) must agree on status."""
    bundled: dict[str, str] = {}
    other: dict[str, str] = {}
    problems: list[str] = []
    for e in entries:
        target = bundled if e.get("source") == "bundled" else other
        name, status = e["name"], e["status"]
        if target.get(name, status) != status:
            problems.append(f"PLUGIN   {name} is listed twice with different status")
        target[name] = status
    return bundled, other, problems


def plugin_problems(entries: list[dict], inv: dict, overlay: dict) -> list[str]:
    bundled, other, problems = plugin_states(entries)
    expected = inv["plugins"].get("bundled") or {}
    for name in sorted(bundled.keys() | expected.keys()):
        if name not in expected:
            problems.append(f"PLUGIN   bundled {name} is new ({bundled[name]}); review, then snapshot-bundled")
        elif name not in bundled:
            problems.append(f"PLUGIN   bundled {name} is gone; review, then snapshot-bundled")
        elif bundled[name] != expected[name]:
            problems.append(f"PLUGIN   bundled {name} is {bundled[name]}, inventory says {expected[name]}")
    keep, disabled = set(inv["plugins"]["keep"]), set(overlay["plugins"]["disabled"])
    for name, status in sorted(other.items()):
        if name in disabled and status != "disabled":
            problems.append(f"PLUGIN   {name} should be disabled but is {status}")
        elif name not in keep | disabled:
            problems.append(f"PLUGIN   {name} is installed but neither kept nor disabled")
    return problems


# --- Host access -----------------------------------------------------------------

def ssh(script: str, *args: str, stdin: bytes | None = None) -> str:
    """Run a /bin/sh script on the host with positional args. Raises on failure."""
    cmd = "/bin/sh -c " + shlex.quote(script) + " agora " + " ".join(shlex.quote(a) for a in args)
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, cmd], input=stdin, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"ssh failed ({r.returncode}): {r.stderr.decode().strip()}")
    return r.stdout.decode()


def fetch_config() -> str:
    return ssh('cat "$HOME/$1"', REMOTE_CONFIG)


def host_skills() -> set[str]:
    # Only the frontmatter's name: (between the first two --- lines); skill bodies quote examples.
    out = ssh('cd "$HOME/.hermes/skills" && find . -name SKILL.md -not -path "*/.archive/*" '
              '-exec awk \'/^---[[:space:]]*$/{n++; next} n==1 && /^name:/{sub(/^name:[[:space:]]*/,""); print; exit}\' {} \\;')
    return {line.strip().strip("\"'") for line in out.splitlines() if line.strip()}


def host_plugins() -> list[dict]:
    """Hermes's own view, bundled plugins included (read-only; leaves config.yaml untouched)."""
    return json.loads(ssh('"$1" plugins list --json 2>/dev/null', HERMES_BIN))


def read_lock(path: Path = VERSION_LOCK) -> dict[str, str]:
    lock = {}
    for line in path.read_text().splitlines():
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            lock[k.strip()] = v.strip()
    return lock


def gateway_running() -> bool:
    return bool(ssh('pgrep -u "$(id -u)" -f "hermes gateway" || true').strip())


# --- Commands ----------------------------------------------------------------------

def build() -> tuple[str, str, str]:
    """(current text, its sha256, merged text)."""
    current = fetch_config()
    data = round_trip_yaml().load(current)
    merge(data, load_overlay())
    return current, hashlib.sha256(current.encode()).hexdigest(), dump(data)


def show_diff(current: str, merged: str) -> bool:
    diff = list(difflib.unified_diff(current.splitlines(True), merged.splitlines(True),
                                     "host/config.yaml", "overlaid/config.yaml", n=1))
    sys.stdout.writelines(diff)
    return bool(diff)


APPLY_SCRIPT = r'''set -eu
f="$HOME/$1"; expected=$2; stamp=$3
current=$(shasum -a 256 "$f" | cut -d" " -f1)
[ "$current" = "$expected" ] || { echo "config.yaml changed since it was read; re-run" >&2; exit 3; }
cp -p "$f" "$f.agora-bak-$stamp"
umask 027
tmp="$f.agora-tmp.$$"
trap 'rm -f "$tmp"' EXIT
cat > "$tmp"
chmod 640 "$tmp"
mv "$tmp" "$f"
trap - EXIT
ls -1t "$f".agora-bak-* | tail -n +$4 | while read -r old; do rm -f "$old"; done
echo "written; backup: ~/$1.agora-bak-$stamp"
'''


FILE_SCRIPT = r'''set -eu
f="$HOME/$1"
umask 077
mkdir -p "$(dirname "$f")"
tmp="$f.agora-tmp.$$"
trap 'rm -f "$tmp"' EXIT
cat > "$tmp"
chmod 600 "$tmp"
[ -f "$f" ] && cp -p "$f" "$f.agora-bak-$2"
mv "$tmp" "$f"
trap - EXIT
echo "written: ~/$1"
'''


def fetch_file(remote: str) -> str | None:
    out = ssh('[ -f "$HOME/$1" ] && cat "$HOME/$1" || printf "\\001missing"', remote)
    return None if out == "\x01missing" else out


def file_changes() -> list[tuple[str, str, str | None, str]]:
    """(overlay name, remote path, current text or None, wanted text) for files that differ."""
    changes = []
    for name, remote in MANAGED_FILES.items():
        wanted = (OVERLAY.parent / name).read_text()
        current = fetch_file(remote)
        if current != wanted:
            changes.append((name, remote, current, wanted))
    return changes


def daemon_problems(*, process: bool = True) -> list[str]:
    """The installed LaunchDaemon, wrapper and Node link match the repo; with process, its gateway runs under launchd."""
    out = ssh('f=$1; [ -f "$f" ] || { echo missing; exit 0; }; stat -f "%Su %Lp" "$f"; cat "$f"', DAEMON_PLIST)
    if out.strip() == "missing":
        return [f"DAEMON   {DAEMON_PLIST} is not installed (operator admin step)"]
    owner_mode, _, body = out.partition("\n")
    problems = []
    if owner_mode.strip() != "root 644":
        problems.append(f"DAEMON   {DAEMON_PLIST} is '{owner_mode.strip()}', expected 'root 644'")
    if body != DAEMON_SOURCE.read_text():
        problems.append(f"DAEMON   installed plist differs from {DAEMON_SOURCE.relative_to(REPO)}")
    wrapper = fetch_file(WRAPPER_REMOTE)
    if wrapper is None:
        problems.append(f"DAEMON   ~/{WRAPPER_REMOTE} is missing (deploy it: agora.hermes_upgrade deploy-launcher)")
    elif wrapper != WRAPPER_SOURCE.read_text():
        problems.append(f"DAEMON   ~/{WRAPPER_REMOTE} differs from {WRAPPER_SOURCE.relative_to(REPO)}")
    node = ssh('l="$HOME/$1"; [ -L "$l" ] && [ -x "$l/bin/node" ] && readlink "$l" || echo BROKEN', NODE_LINK).strip()
    if node == "BROKEN":
        problems.append(f"DAEMON   ~/{NODE_LINK} is missing or has no bin/node")
    if not process:
        return problems
    if ssh('[ -e "$HOME/$1" ] && echo held || true', GATEWAY_HOLD).strip() == "held":
        problems.append(f"DAEMON   ~/{GATEWAY_HOLD} exists: the launch wrapper keeps the gateway down, also after a "
                        "reboot (an unfinished upgrade? `agora.hermes_upgrade status`; remove it to start)")
    ppids = ssh('ps -o ppid=,command= -U "$(id -u)" | grep -F "gateway run" | grep -v grep | '
                'awk "{print \\$1}" || true').split()
    if not ppids:
        problems.append("DAEMON   no gateway process is running")
    elif "1" not in ppids:
        problems.append(f"DAEMON   gateway running but not under launchd (ppid {', '.join(ppids)})")
    return problems


def marker_problems() -> list[str]:
    out = ssh('f=$1; [ -f "$f" ] || { echo missing; exit 0; }; '
              'echo "$(stat -f "%Su %Lp" "$f")"; cat "$f"', UPDATE_MARKER)
    if out.strip() == "missing":
        return [f"UPDATES  {UPDATE_MARKER} is missing: Hermes can update itself (operator admin step)"]
    owner_mode, _, body = out.partition("\n")
    problems = []
    if owner_mode.strip() != "root 644":
        problems.append(f"UPDATES  {UPDATE_MARKER} is '{owner_mode.strip()}', expected 'root 644'")
    try:
        marker = json.loads(body)
        if (marker.get("schema"), marker.get("deployment_kind"), marker.get("manager")) != (1, "image", "agora"):
            problems.append(f"UPDATES  {UPDATE_MARKER} has unexpected content")
    except json.JSONDecodeError:
        problems.append(f"UPDATES  {UPDATE_MARKER} is not valid JSON (Hermes still refuses, but fix it)")
    return problems


def cmd_plan(_: argparse.Namespace) -> int:
    current, _, merged = build()
    changed = show_diff(current, merged)
    for name, remote, cur, wanted in file_changes():
        changed = True
        sys.stdout.writelines(difflib.unified_diff((cur or "").splitlines(True), wanted.splitlines(True),
                                                   f"host/{remote}", f"overlay/{name}", n=1))
    if not changed:
        print("No changes: host already matches the overlay.")
    return 0


def cmd_apply(_: argparse.Namespace) -> int:
    apply()
    if gateway_running():
        print("NOTE: the gateway is running; restart it for changes to take effect.")
    return cmd_verify(_)


def apply() -> None:
    """Write the overlay (config merge + managed files) to the host. Raises SystemExit on failure."""
    current, sha, merged = build()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    if not show_diff(current, merged):
        print("No changes: host config already matches the overlay.")
    else:
        print(ssh(APPLY_SCRIPT, REMOTE_CONFIG, sha, stamp, str(KEEP_BACKUPS + 1),
                  stdin=merged.encode()).strip())
    for name, remote, _cur, wanted in file_changes():
        print(ssh(FILE_SCRIPT, remote, stamp, stdin=wanted.encode()).strip())


# Problems an upgrade can raise that need the operator's review rather than a rollback:
# a new bundled skill or plugin, or one that's gone (D13 stops and asks; see agora.hermes_upgrade).
REVIEW_PREFIXES = ("SKILL ", "PLUGIN   bundled ")


def needs_review(problem: str) -> bool:
    return problem.startswith(REVIEW_PREFIXES) and ("neither kept nor disabled" in problem
                                                    or " is new " in problem or " is gone" in problem)


MACHINES = AGENT_DIR / "overlay" / "machines.yaml"
REGISTRY_REMOTE = ".hermes/gateway-connections.json"
OPENCODE_LOCK = REPO / "agents" / "opencode" / "version.lock"
REGISTRY_FIELDS = ("kind", "user", "host", "keyPath", "agentExec")

MACHINE_SCRIPT = r'''key=$1 bin=$2 alias=${3:-}
echo "@@registry"; cat "$HOME/.hermes/gateway-connections.json" 2>/dev/null || true
printf '\n@@key\n'; if [ -f "$key" ]; then stat -f %Lp "$key"; ssh-keygen -lf "$key" | awk '{print $2}'; fi
printf '\n@@hostkey\n'; ssh-keygen -F localhost -l -f "$HOME/.ssh/known_hosts" 2>/dev/null | awk '/ED25519/ {print $3}'
printf '\n@@hop\n'
ssh -n -T -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -i "$key" \
  coder@localhost "id -un; $bin --version </dev/null" 2>&1 || echo "exit $?"
printf '\n@@alias\n'
if [ -n "$alias" ]; then ssh -n -T -o ConnectTimeout=10 "$alias" id -un 2>&1 || echo "exit $?"; fi
'''


def parse_sections(out: str) -> dict[str, str]:
    """Split '@@name' sections of a remote script's output."""
    sections: dict[str, list[str]] = {}
    current = None
    for line in out.splitlines():
        if line.startswith("@@"):
            current = line[2:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def machine_problems_from(name: str, want: dict, sections: dict[str, str], opencode_version: str) -> list[str]:
    """Checks for one machine (T-PIPE-02), from MACHINE_SCRIPT's output. Pure, for tests."""
    problems = []
    try:
        entries = json.loads(sections.get("registry") or "{}").get("connections") or []
    except json.JSONDecodeError:
        entries = None
        problems.append(f"MACHINE  ~/{REGISTRY_REMOTE} is not valid JSON")
    if entries is not None:
        entry = next((e for e in entries if isinstance(e, dict) and e.get("id") == name), None)
        if entry is None:
            problems.append(f"MACHINE  {name} is not in ~/{REGISTRY_REMOTE} (hermes machines add …)")
        else:
            for field in REGISTRY_FIELDS:
                if entry.get(field) != want[field]:
                    problems.append(f"MACHINE  {name}.{field} is {entry.get(field)!r}, expected {want[field]!r}")
    key = (sections.get("key") or "").split()
    if not key:
        problems.append(f"MACHINE  {name} key {want['keyPath']} is missing")
    else:
        if key[0] != "600":
            problems.append(f"MACHINE  {name} key mode is {key[0]}, expected 600")
        if len(key) < 2 or key[1] != want["key_fingerprint"]:
            problems.append(f"MACHINE  {name} key fingerprint differs from overlay/machines.yaml")
    if sections.get("hostkey") != want["host_key_fingerprint"]:
        problems.append(f"MACHINE  {name}: localhost ED25519 host key in known_hosts is "
                        f"{sections.get('hostkey') or 'missing'}, expected {want['host_key_fingerprint']}")
    hop = (sections.get("hop") or "").splitlines()
    expected_hop = [want["user"], f"opencode {opencode_version}"]
    if hop != expected_hop:
        problems.append(f"MACHINE  {name} hop as {want['user']}@{want['host']} returned {' | '.join(hop) or 'nothing'!r}, "
                        f"expected {' | '.join(expected_hop)!r}")
    alias = want.get("ssh_alias")
    if alias and sections.get("alias") != want["user"]:
        problems.append(f"MACHINE  {name}: ssh alias {alias} (~/.ssh/config, git fetch) returned "
                        f"{sections.get('alias') or 'nothing'!r}, expected {want['user']!r}")
    return problems


def machine_problems() -> list[str]:
    machines = load_plain(MACHINES)
    opencode_version = read_lock(OPENCODE_LOCK)["version"]
    problems = []
    for name, want in machines.items():
        out = ssh(MACHINE_SCRIPT, want["keyPath"], want["opencode"], want.get("ssh_alias", ""))
        problems += machine_problems_from(name, want, parse_sections(out), opencode_version)
    return problems


# GitHub CLI (T-PIPE-04): pinned binary, logged in from the .env token (gh's own file store, not the Keychain, so
# unattended pushes work after a reboot with nobody logged in), and git getting credentials through gh. Hermes strips
# GITHUB_TOKEN from every command it runs, so gh's login is how its commands reach GitHub. Token values never printed.
GH_SCRIPT = r'''bin=$1 link=$2
printf '@@sha\n'; shasum -a 256 "$bin" 2>/dev/null | awk '{print $1}'
printf '@@link\n'; readlink "$link"
printf '@@auth\n'; "$link" auth status --hostname github.com >/dev/null 2>&1 && echo ok || echo "not logged in"
printf '@@store\n'; stat -f %Lp ~/.config/gh/hosts.yml 2>/dev/null || echo missing
printf '@@match\n'
a=$("$link" auth token --hostname github.com 2>/dev/null | tr -d '\n' | shasum -a 256)
b=$(sed -n 's/^GITHUB_TOKEN=//p' ~/.hermes/.env | tr -d '\n' | shasum -a 256)
[ -n "$a" ] && [ "$a" = "$b" ] && echo same || echo differs
printf '@@helper\n'; git config --global --get-all credential.https://github.com.helper | tail -1
'''


def gh_problems_from(sections: dict[str, str], lock: dict[str, str]) -> list[str]:
    checks = [
        ("sha", lock["binary_sha256"], "binary sha256 differs from tools/gh.lock"),
        ("link", lock["binary"], f"~/.local/bin/gh does not point to {lock['binary']}"),
        ("auth", "ok", "not logged in to github.com (gh auth status)"),
        ("store", "600", "~/.config/gh/hosts.yml is missing or not mode 600"),
        ("match", "same", "gh's token differs from GITHUB_TOKEN in ~/.hermes/.env (rotate both: push-env, then log in again)"),
        ("helper", f"!{lock['symlink']} auth git-credential", "git does not get github.com credentials through gh (gh auth setup-git)"),
    ]
    return [f"GH       {text}" for key, want, text in checks if sections.get(key, "").strip() != want]


def gh_problems() -> list[str]:
    lock = read_lock(GH_LOCK)
    return gh_problems_from(parse_sections(ssh(GH_SCRIPT, lock["binary"], lock["symlink"])), lock)


def verify_problems(expected_commit: str | None = None, *, daemon: bool = True) -> list[str]:
    """Everything verify checks. expected_commit defaults to version.lock's (an upgrade passes its target).
    daemon=False skips the gateway-process check (an upgrade verifies while the gateway is held)."""
    problems: list[str] = []

    lock = read_lock()
    expected = expected_commit or lock["commit"]
    head = ssh('git -C "$1" rev-parse HEAD && git -C "$1" status --porcelain', lock["install_dir"]).split("\n", 1)
    if head[0].strip() != expected:
        problems.append(f"VERSION  checkout at {head[0].strip()[:12]}, expected {expected[:12]}")
    if len(head) > 1 and head[1].strip():
        problems.append("VERSION  checkout has local changes")

    live = YAML(typ="safe").load(fetch_config())
    overlay, inv = load_overlay(), load_plain(INVENTORY)
    problems += drift(live, overlay)

    for name in unlisted(host_skills(), inv["skills"]["keep"], inv["skills"]["essential"],
                         overlay["skills"]["disabled"]):
        problems.append(f"SKILL    {name} is installed but neither kept nor disabled")
    problems += plugin_problems(host_plugins(), inv, overlay)
    problems += [f"FILE     ~/{remote} differs from overlay/{name}" for name, remote, _c, _w in file_changes()]
    problems += marker_problems()
    problems += daemon_problems(process=daemon)
    problems += machine_problems()
    problems += gh_problems()
    return problems


def cmd_verify(_: argparse.Namespace) -> int:
    lock = read_lock()
    problems = verify_problems()
    if problems:
        print("\n".join(problems))
        print(f"FAIL: {len(problems)} problem(s).")
        return 1
    print(f"OK: Hermes {lock['version']} @ {lock['commit'][:12]}, overlay matches, "
          "no unlisted skills or plugins, daemon installed and running, SSH machines as recorded, "
          f"gh {read_lock(GH_LOCK)['version']} logged in.")
    return 0


def cmd_snapshot_bundled(_: argparse.Namespace) -> int:
    """Record the host's bundled plugins and their status in inventory.yaml (review the git diff)."""
    bundled, _other, problems = plugin_states(host_plugins())
    if problems:
        print("\n".join(problems))
        return 1
    y = round_trip_yaml()
    inv = y.load(INVENTORY.read_text())
    inv["plugins"]["bundled"] = dict(sorted(bundled.items()))
    buf = io.StringIO()
    y.dump(inv, buf)
    INVENTORY.write_text(buf.getvalue())
    print(f"Recorded {len(bundled)} bundled plugins in {INVENTORY.relative_to(REPO)}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agora.hermes_overlay", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, text in (("plan", cmd_plan, "show what apply would change"),
                           ("apply", cmd_apply, "write the overlay to the host, then verify"),
                           ("verify", cmd_verify, "check the host against the overlay; exit 1 on drift"),
                           ("snapshot-bundled", cmd_snapshot_bundled,
                            "record the host's bundled plugins in inventory.yaml")):
        sub.add_parser(name, help=text).set_defaults(fn=fn)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
