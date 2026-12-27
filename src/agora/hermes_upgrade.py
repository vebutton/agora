"""Hermes upgrade routine (D13, T-HERMES-08): plan, upgrade, roll back.

    uv run python -m agora.hermes_upgrade deploy-launcher        # wrapper + Node link on the host (once, and on change)
    uv run python -m agora.hermes_upgrade plan v1.1.1            # D13 step 1: what changes, from the release notes and the tree
    uv run python -m agora.hermes_upgrade run v1.1.1 --approved  # D11: only with the operator's go-ahead
    uv run python -m agora.hermes_upgrade continue               # after a review stop (new bundled skills/plugins)
    uv run python -m agora.hermes_upgrade rollback               # back to the version before the last upgrade
    uv run python -m agora.hermes_upgrade status

Never uses `hermes update` (the root-owned marker refuses it, and it can't target a pinned commit). Instead it does
what `hermes update` and the installer both end with: move the checkout to the release commit, then run Hermes's own
completion tail (`hermes_cli/source_completion.py --finish-update`: launchers, Python/Node deps via PM, product
builds incl. the Webapp, config migration, skills sync).

Sequence, with the gateway held (launch wrapper waits on ~/agora/gateway.hold, so nothing writes to the home):
  hold -> back up ~/.hermes (minus checkout, envs, caches, logs) -> checkout -> completion -> Node link ->
  overlay apply -> verify -> [review stop] -> release -> smoke -> version.lock.
Any failure after the hold rolls back automatically: old checkout, restore the home copy, completion, Node link, release.
A review stop (new or gone bundled skills/plugins) keeps the gateway held and waits for `continue` or `rollback`.
State lives on the host in ~/agora/upgrades/<stamp>/state.json (~/agora/upgrades/current points at the latest).
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

from agora import hermes_overlay as ov

UPSTREAM = "NousResearch/hermes-agent"
UPGRADES = "agora/upgrades"  # under the hermes home
# Not backed up: rebuilt by checkout or completion, or disposable. Everything else in ~/.hermes is.
BACKUP_EXCLUDES = ("hermes-agent", "installs", "tools", "logs", "cache", "audio_cache", "image_cache")
STOP_TIMEOUT = 180    # SIGUSR1 drains: waits for a running turn
START_TIMEOUT = 240   # first start after an upgrade can rebuild caches
# The answer must not appear in the prompt: an error that echoes the prompt must not pass (it did, 2026-12-26).
SMOKE_PROMPT, SMOKE_ANSWER = "What is 17 times 23? Answer with just the number.", "391"
WEBAPP = "http://127.0.0.1:9120/"


class Failed(Exception):
    """A step failed: roll back."""


class ReviewNeeded(Exception):
    """Verify found only review items: stop, keep the gateway held, ask the operator."""


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def ssh(script: str, *args: str, check: bool = True, timeout: int = 1800) -> subprocess.CompletedProcess[str]:
    cmd = "/bin/sh -c " + shlex.quote(script) + " agora " + " ".join(shlex.quote(a) for a in args)
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", ov.HOST, cmd], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise Failed(f"host command failed ({r.returncode}): {(r.stderr or r.stdout).strip()[-800:]}")
    return r


def out(script: str, *args: str, **kw) -> str:
    return ssh(script, *args, **kw).stdout.strip()


# --- Pure helpers (tested) ---------------------------------------------------------

def parse_version(tag: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(map(int, m.groups())) if m else None  # type: ignore[return-value]


def releases_between(tags: list[str], old: str, new: str) -> list[str]:
    """Stable vX.Y.Z tags in (old, new], oldest first. Canary and other tags are ignored."""
    lo, hi = parse_version(old), parse_version(new)
    picked = [t for t in tags if (v := parse_version(t)) and lo < v <= hi]
    return sorted(picked, key=parse_version)


NOTABLE = re.compile(r"(?i)secur|vulnerab|GHSA-|CVE-|breaking|removed|deprecat|migrat|renamed|no longer|default")


def notable_lines(body: str) -> list[str]:
    """Release-note lines worth an operator's eye: the whole Security section, plus flagged lines elsewhere."""
    picked, in_security = [], False
    for line in body.splitlines():
        if line.startswith("#"):
            in_security = "security" in line.lower()
            continue
        if line.strip() and (in_security or NOTABLE.search(line)):
            picked.append(line.strip())
    return picked


def node_version(lock_json: str) -> str:
    """The darwin-arm64 Node version PM pins (pm/lock.json)."""
    m = re.search(r"/node-v([\d.]+)-darwin-arm64\.tar", lock_json)
    if not m:
        raise Failed("can't read the Node version from pm/lock.json")
    return m.group(1)


def update_lock_text(text: str, fields: dict[str, str]) -> str:
    """Replace key=value lines in version.lock, keeping comments and order."""
    lines = []
    for line in text.splitlines():
        key = line.split("=", 1)[0].strip() if "=" in line and not line.startswith("#") else None
        lines.append(f"{key}={fields[key]}" if key in fields else line)
    return "\n".join(lines) + "\n"


# --- Upstream and tree facts --------------------------------------------------------------

def gh(*args: str) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise Failed(f"gh {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def resolve(version: str) -> tuple[str, str]:
    """(tag object, commit) from GitHub, cross-checked against a fetch into the host checkout."""
    if not parse_version(version):
        raise Failed(f"{version} is not a stable release tag (vX.Y.Z)")
    ref = json.loads(gh("api", f"repos/{UPSTREAM}/git/ref/tags/{version}"))["object"]
    tag_obj, commit = ref["sha"], ref["sha"]
    if ref["type"] == "tag":
        commit = json.loads(gh("api", f"repos/{UPSTREAM}/git/tags/{tag_obj}"))["object"]["sha"]
    co = ov.read_lock()["install_dir"]
    ssh('cd "$1" && git fetch -q origin tag "$2"', co, version, timeout=600)
    host = out('cd "$1" && git rev-parse "$2" "$2^{commit}"', co, version).split()
    if host != [tag_obj, commit]:
        raise Failed(f"{version}: GitHub says {tag_obj[:12]}/{commit[:12]}, the host fetch says {host}")
    return tag_obj, commit


def tree_facts(commit: str) -> dict:
    co = ov.read_lock()["install_dir"]
    cfg = out('cd "$1" && git show "$2:hermes_cli/config_defaults.py" | grep -m1 \'"_config_version"\'', co, commit)
    skills = out('cd "$1" && git ls-tree -r --name-only "$2" -- skills | grep "/SKILL.md$" | sed "s#/SKILL.md##"',
                 co, commit).splitlines()
    return {"config_version": re.search(r"(\d+)", cfg).group(1),
            "node": node_version(out('cd "$1" && git show "$2:pm/lock.json"', co, commit)),
            "skills": set(skills)}


def show_notes(old: str, new: str) -> None:
    tags = [r["tagName"] for r in json.loads(gh("release", "list", "-R", UPSTREAM, "--limit", "200",
                                                "--exclude-pre-releases", "--json", "tagName"))]
    for tag in releases_between(tags, old, new):
        body = json.loads(gh("release", "view", tag, "-R", UPSTREAM, "--json", "body"))["body"]
        lines = notable_lines(body)
        print(f"\n## {tag}  https://github.com/{UPSTREAM}/releases/tag/{tag}")
        for line in lines[:40]:
            print(f"  {line[:300]}")
        if len(lines) > 40:
            print(f"  ... {len(lines) - 40} more flagged lines: read the full notes")


# --- Gateway control (hold file + SIGUSR1; see agents/hermes/launchd/gateway-launch.sh) ---------

GATEWAY_PIDS = 'ps -o pid=,ppid=,command= -U "$(id -u)" | grep -F "gateway run" | grep -v -e grep -e "sh -c" | awk "{print \\$1, \\$2}" || true'


def gateway_pid() -> str | None:
    for line in out(GATEWAY_PIDS).splitlines():
        pid, ppid = line.split()
        if ppid == "1":
            return pid
    return None


def hold_and_stop() -> None:
    ssh('mkdir -p "$HOME/agora" && touch "$HOME/$1"', ov.GATEWAY_HOLD)
    pid = gateway_pid()
    if pid:
        log(f"gateway {pid}: SIGUSR1 (drains, exits 75; launchd relaunches the wrapper, which waits on the hold)")
        ssh('kill -USR1 "$1"', pid)
    deadline = time.time() + STOP_TIMEOUT
    while time.time() < deadline:
        if not out(GATEWAY_PIDS):
            log("gateway stopped and held")
            return
        time.sleep(3)
    raise Failed(f"gateway still running {STOP_TIMEOUT}s after SIGUSR1")


def release_and_wait() -> str:
    ssh('rm -f "$HOME/$1"', ov.GATEWAY_HOLD)
    deadline = time.time() + START_TIMEOUT
    while time.time() < deadline:
        pid = gateway_pid()
        if pid and out('curl -s -o /dev/null -w "%{http_code}" --max-time 5 "$1" || true', WEBAPP) in ("200", "302"):
            log(f"gateway {pid} up under launchd, Webapp answering")
            return pid
        time.sleep(4)
    raise Failed(f"gateway not up (with the Webapp answering) {START_TIMEOUT}s after release")


# --- Host steps --------------------------------------------------------------------------

def other_hermes_processes() -> list[str]:
    """Hermes processes besides the gateway tree (a CLI chat, a stray update) that could write to the home."""
    rows = out('ps -o pid=,ppid=,command= -U "$(id -u)" | grep -F "/.hermes/" | grep -v -e grep -e "sh -c" || true')
    gw = gateway_pid()
    return [r for r in rows.splitlines() if r.strip() and gw not in r.split()[:2] and "gateway run" not in r]


def backup(udir: str) -> None:
    excl = " ".join(f"--exclude=/{d}/" for d in BACKUP_EXCLUDES)
    ssh(f'set -e; mkdir -p "$HOME/$1/home"; rsync -a {excl} "$HOME/.hermes/" "$HOME/$1/home/"', udir)
    size = out('du -sh "$HOME/$1/home" | cut -f1', udir)
    log(f"home backed up to ~/{udir}/home ({size})")


def restore(udir: str) -> None:
    # -c: compare checksums. Without it rsync skips a file changed within the same second at the same size.
    # Excluded folders (checkout, envs, caches) are left alone on the receiver; --delete removes new files.
    excl = " ".join(f"--exclude=/{d}/" for d in BACKUP_EXCLUDES)
    ssh(f'set -e; [ -d "$HOME/$1/home" ]; rsync -a -c --delete {excl} "$HOME/$1/home/" "$HOME/.hermes/"', udir)
    log(f"home restored from ~/{udir}/home")


def checkout(commit: str) -> None:
    co = ov.read_lock()["install_dir"]
    ssh('set -e; cd "$1"; [ -z "$(git status --porcelain)" ] || { echo "checkout has local changes" >&2; exit 1; }; '
        'git checkout -q --detach "$2"; [ "$(git rev-parse HEAD)" = "$2" ]', co, commit)
    log(f"checkout at {commit[:12]}")


def completion(udir: str, label: str) -> None:
    """Hermes's own install/update tail, as the installer's `products` stage runs it."""
    co = ov.read_lock()["install_dir"]
    logf = f"{udir}/completion-{label}.log"
    log(f"completion ({label}): launchers, deps, products, config migration, skills sync; log ~/{logf}")
    r = ssh('cd "$1" || exit 1; py=$(sed -n "s/^exec \\([^ ]*python3*\\) .*/\\1/p" "$1/.hermes/bin/hermes" | head -1); '
            '[ -x "$py" ] || { echo "no bootstrap python in the launcher" >&2; exit 1; }; '
            '"$py" -I -B -X utf8 hermes_cli/source_completion.py --source "$1" --finish-update > "$HOME/$2" 2>&1',
            co, logf, check=False, timeout=3600)
    if r.returncode != 0:
        tail = out('tail -25 "$HOME/$1"', logf, check=False)
        raise Failed(f"completion ({label}) exited {r.returncode}:\n{tail}")


def link_node(version: str) -> str:
    target = f".hermes/tools/node-{version}-darwin-arm64"
    ssh('set -e; [ -x "$HOME/$1/bin/node" ] || { echo "$1/bin/node missing" >&2; exit 1; }; '
        'mkdir -p "$HOME/agora"; ln -sfn "$HOME/$1" "$HOME/$2"', target, ov.NODE_LINK)
    log(f"~/{ov.NODE_LINK} -> ~/{target}")
    return target


def apply_overlay_and_verify(commit: str) -> None:
    log("overlay apply")
    try:
        ov.apply()
    except SystemExit as e:
        raise Failed(f"overlay apply failed: {e}")
    problems = ov.verify_problems(commit, daemon=False)
    review = [p for p in problems if ov.needs_review(p)]
    hard = [p for p in problems if not ov.needs_review(p)]
    if hard:
        raise Failed("verify after the overlay:\n  " + "\n  ".join(problems))
    if review:
        raise ReviewNeeded("\n  ".join(review))
    log("verify: overlay matches (gateway check follows the release)")


def smoke(commit: str) -> None:
    hermes = ov.HERMES_BIN
    ver = out('"$1" --version 2>&1 | head -1', hermes)
    if commit[:12] not in ver:
        raise Failed(f"`hermes --version` says {ver!r}, expected {commit[:12]}")
    log(f"version: {ver}")
    check = Path(ov.REPO, "shared/endpoint-check/check.sh").read_bytes()
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", ov.HOST, "sh -s"], input=check, capture_output=True)
    if r.returncode != 0:
        raise Failed("endpoint check failed:\n" + r.stdout.decode())
    log("endpoint check: all passed")
    reply = out('cd "$HOME" && "$1" chat -Q -q "$2" </dev/null 2>&1 | tail -20', hermes, SMOKE_PROMPT,
                check=False, timeout=300)
    if SMOKE_ANSWER not in reply.split():
        raise Failed(f"one-shot chat didn't answer {SMOKE_ANSWER}:\n{reply[-600:]}")
    log("one-shot chat through the model: ok")
    problems = ov.verify_problems(commit)
    if problems:
        raise Failed("final verify:\n  " + "\n  ".join(problems))
    log("final verify: ok (incl. gateway under launchd)")


# --- State ---------------------------------------------------------------------------------------

def save_state(st: dict) -> None:
    payload = json.dumps(st, indent=2)
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", ov.HOST,
                        f'set -e; mkdir -p "$HOME/{st["dir"]}"; cat > "$HOME/{st["dir"]}/state.json"; '
                        f'ln -sfn "$(basename "{st["dir"]}")" "$HOME/{UPGRADES}/current"'],
                       input=payload, text=True, capture_output=True)
    if r.returncode != 0:
        raise Failed(f"can't save state: {r.stderr.strip()}")


def load_state() -> dict:
    txt = out('cat "$HOME/$1/current/state.json" 2>/dev/null || true', UPGRADES)
    if not txt:
        raise SystemExit("no upgrade recorded on the host")
    return json.loads(txt)


def stage(st: dict, name: str) -> None:
    st["stage"] = name
    st.setdefault("history", []).append([name, datetime.now(UTC).isoformat(timespec="seconds")])
    save_state(st)


# --- Flows ----------------------------------------------------------------------------------------

def finish(st: dict) -> int:
    """Release, smoke test, record the pin. Rolls back on failure."""
    try:
        stage(st, "releasing")
        release_and_wait()
        stage(st, "smoke")
        smoke(st["to_commit"])
    except (Failed, subprocess.TimeoutExpired) as e:
        log(f"FAILED: {e}")
        return rollback_flow(st, reason=str(e))
    installer_sha = out('cd "$1" && git show "$2:scripts/install.sh" | shasum -a 256 | cut -d" " -f1',
                        ov.read_lock()["install_dir"], st["to_commit"])
    ov.VERSION_LOCK.write_text(update_lock_text(ov.VERSION_LOCK.read_text(), {
        "version": st["to_version"], "commit": st["to_commit"], "tag_object": st["to_tag_object"],
        "installer": f"scripts/install.sh@{st['to_version']}", "installer_sha256": installer_sha,
        "installed": date.today().isoformat()}))
    stage(st, "done")
    log(f"DONE: Hermes {st['to_version']} @ {st['to_commit'][:12]}; version.lock updated (commit it). "
        f"Backup kept at ~/{st['dir']}/home.")
    return 0


def rollback_flow(st: dict, reason: str = "requested") -> int:
    log(f"ROLLBACK to {st['from_version']} ({reason.splitlines()[0][:120]})")
    st["rollback_reason"] = reason
    try:
        stage(st, "rolling-back")
        hold_and_stop()
        checkout(st["from_commit"])
        if st.get("backed_up"):
            restore(st["dir"])
        completion(st["dir"], "rollback")
        ssh('ln -sfn "$1" "$HOME/$2"', st["from_node_link"], ov.NODE_LINK)
        release_and_wait()
        problems = ov.verify_problems(st["from_commit"])
        if problems:
            raise Failed("verify after rollback:\n  " + "\n  ".join(problems))
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", ov.HOST, "sh -s"],
                           input=Path(ov.REPO, "shared/endpoint-check/check.sh").read_bytes(), capture_output=True)
        if r.returncode != 0:
            raise Failed("endpoint check after rollback failed:\n" + r.stdout.decode())
    except (Failed, subprocess.TimeoutExpired) as e:
        st["rollback_error"] = str(e)
        stage(st, "rollback-failed")
        log(f"ROLLBACK FAILED: {e}\nThe gateway may still be held (~/{ov.GATEWAY_HOLD}). Backup: ~/{st['dir']}/home.")
        return 2
    stage(st, "rolled-back")
    log(f"rolled back: Hermes {st['from_version']} @ {st['from_commit'][:12]}, verify and endpoint check pass")
    return 1 if reason != "requested" else 0


def cmd_plan(a: argparse.Namespace) -> int:
    lock = ov.read_lock()
    tag_obj, commit = resolve(a.version)
    old, new = tree_facts(lock["commit"]), tree_facts(commit)
    print(f"Hermes {lock['version']} @ {lock['commit'][:12]}  ->  {a.version} @ {commit[:12]} (tag {tag_obj[:12]})")
    print(f"config schema: {old['config_version']} -> {new['config_version']}   Node: {old['node']} -> {new['node']}")
    added, gone = sorted(new["skills"] - old["skills"]), sorted(old["skills"] - new["skills"])
    print(f"bundled skills: +{len(added)} -{len(gone)}")
    for s in added:
        print(f"  + {s}   (starts enabled: add to the inventory keep list or overlay skills.disabled)")
    for s in gone:
        print(f"  - {s}")
    print("\nRelease notes, flagged lines (D13 step 1; read the full notes for anything that matters):")
    show_notes(lock["version"], a.version)
    return 0


def cmd_run(a: argparse.Namespace) -> int:
    if not a.approved:
        raise SystemExit("D11: pass --approved only with the operator's explicit go-ahead for this version")
    lock = ov.read_lock()
    tag_obj, commit = resolve(a.version)
    if commit == lock["commit"]:
        raise SystemExit(f"already at {a.version}")
    log("preflight: verify")
    problems = ov.verify_problems()
    if problems:
        raise SystemExit("preflight verify failed:\n  " + "\n  ".join(problems))
    if busy := out('lsof "$HOME/.hermes/.hermes-update-in-progress.lock" 2>/dev/null || true'):
        raise SystemExit(f"an update lock is held:\n{busy}")
    if others := other_hermes_processes():
        raise SystemExit("other Hermes processes are running (close them first):\n  " + "\n  ".join(others))
    new_node = tree_facts(commit)["node"]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    st = {"dir": f"{UPGRADES}/{stamp}", "from_version": lock["version"], "from_commit": lock["commit"],
          "from_node_link": out('readlink "$HOME/$1"', ov.NODE_LINK), "to_version": a.version,
          "to_commit": commit, "to_tag_object": tag_obj, "to_node": new_node, "backed_up": False}
    stage(st, "preflight-ok")
    log(f"upgrade {lock['version']} -> {a.version}; state ~/{st['dir']}/state.json")
    try:
        hold_and_stop()
        stage(st, "held")
    except Failed as e:
        ssh('rm -f "$HOME/$1"', ov.GATEWAY_HOLD, check=False)
        stage(st, "aborted")
        log(f"ABORTED before any change: {e}")
        return 1
    try:
        if others := other_hermes_processes():
            raise Failed("Hermes processes still running with the gateway held:\n  " + "\n  ".join(others))
        backup(st["dir"])
        st["backed_up"] = True
        stage(st, "backed-up")
        checkout(commit)
        stage(st, "checked-out")
        completion(st["dir"], "upgrade")
        stage(st, "completed")
        link_node(new_node)
        apply_overlay_and_verify(commit)
    except ReviewNeeded as r:
        st["review"] = str(r)
        stage(st, "review")
        log("REVIEW STOP: the gateway stays held (down). New or gone bundled items:\n  " + str(r) +
            "\nDecide each (inventory keep list, overlay skills.disabled/plugins.disabled, or snapshot-bundled),"
            "\nthen `continue`; or `rollback`.")
        return 3
    except (Failed, subprocess.TimeoutExpired) as e:
        log(f"FAILED: {e}")
        return rollback_flow(st, reason=str(e))
    return finish(st)


def cmd_continue(_: argparse.Namespace) -> int:
    st = load_state()
    if st["stage"] != "review":
        raise SystemExit(f"last upgrade is at stage {st['stage']!r}, not 'review'")
    try:
        apply_overlay_and_verify(st["to_commit"])
    except ReviewNeeded as r:
        log("still needs review:\n  " + str(r))
        return 3
    except Failed as e:
        log(f"FAILED: {e}")
        return rollback_flow(st, reason=str(e))
    return finish(st)


def cmd_rollback(_: argparse.Namespace) -> int:
    st = load_state()
    if st["stage"] in ("rolled-back", "aborted"):
        raise SystemExit(f"last upgrade is already {st['stage']}")
    if st["stage"] == "done":
        ov.VERSION_LOCK.write_text(update_lock_text(ov.VERSION_LOCK.read_text(), {
            "version": st["from_version"], "commit": st["from_commit"]}))
        log("version.lock set back to the previous version (restore its other fields from git: git checkout -p)")
    return rollback_flow(st)


def cmd_status(_: argparse.Namespace) -> int:
    held = out('[ -e "$HOME/$1" ] && echo yes || echo no', ov.GATEWAY_HOLD)
    print(f"gateway hold file (~/{ov.GATEWAY_HOLD}): {held}; gateway pid: {gateway_pid() or 'none'}")
    st = load_state()
    print(json.dumps({k: v for k, v in st.items() if k != "history"}, indent=2))
    print("history:", ", ".join(f"{n}@{t[11:19]}" for n, t in st.get("history", [])))
    return 0


def cmd_deploy_launcher(_: argparse.Namespace) -> int:
    """Install the launch wrapper and point the Node link at the pinned version's Node (no gateway change)."""
    body = ov.WRAPPER_SOURCE.read_bytes()
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", ov.HOST,
                        f'set -e; mkdir -p "$HOME/agora/bin"; t="$HOME/{ov.WRAPPER_REMOTE}.tmp.$$"; cat > "$t"; '
                        f'chmod 755 "$t"; mv "$t" "$HOME/{ov.WRAPPER_REMOTE}"'], input=body, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr.decode())
    print(f"wrapper: ~/{ov.WRAPPER_REMOTE}")
    link_node(tree_facts(ov.read_lock()["commit"])["node"])
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agora.hermes_upgrade", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn in (("plan", cmd_plan), ("run", cmd_run)):
        sp = sub.add_parser(name)
        sp.add_argument("version")
        sp.set_defaults(fn=fn)
        if name == "run":
            sp.add_argument("--approved", action="store_true", help="the operator gave the go-ahead (D11)")
    for name, fn in (("continue", cmd_continue), ("rollback", cmd_rollback), ("status", cmd_status),
                     ("deploy-launcher", cmd_deploy_launcher)):
        sub.add_parser(name).set_defaults(fn=fn)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except Failed as e:
        raise SystemExit(f"FAILED: {e}")


if __name__ == "__main__":
    raise SystemExit(main())
