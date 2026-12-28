from agora import hermes_overlay as ov
from agora import hermes_upgrade as up


def test_releases_between_stable_only_in_order():
    tags = ["canary.20261226T064437Z-v1.1.1", "v1.1.1", "v1.1.0", "v1.0.8", "v1.0.0", "v0.23.5", "rc.1-v1.1.1"]
    assert up.releases_between(tags, "v1.0.0", "v1.1.1") == ["v1.0.8", "v1.1.0", "v1.1.1"]


def test_parse_version_rejects_non_release():
    assert up.parse_version("v1.2.3") == (1, 2, 3)
    assert up.parse_version("canary.1-v1.2.3") is None
    assert up.parse_version("1.2.3") is None


def test_notable_lines_takes_security_section_and_flagged_lines():
    body = "\n".join([
        "## Highlights", "- faster things", "- plugin auto-update on by default",
        "### Security", "- dashboard hardening (GHSA-x)", "- safer chats",
        "### Fixes", "- typo",
    ])
    assert up.notable_lines(body) == ["- plugin auto-update on by default", "- dashboard hardening (GHSA-x)",
                                      "- safer chats"]


def test_node_version_from_lock():
    lock = '{"packages": {"node": {"artifacts": {"darwin-arm64": {"url": ' \
           '"https://nodejs.org/dist/v26.15.1/node-v26.15.1-darwin-arm64.tar.xz"}}}}}'
    assert up.node_version(lock) == "26.15.1"


def test_update_lock_text_keeps_comments_and_order():
    text = "# pin\nversion=v1.0.0\ncommit=aaa\nupstream=x\n"
    assert up.update_lock_text(text, {"version": "v1.1.1", "commit": "bbb"}) == \
        "# pin\nversion=v1.1.1\ncommit=bbb\nupstream=x\n"


def test_needs_review_only_for_new_or_gone_items():
    assert ov.needs_review("SKILL    foo is installed but neither kept nor disabled")
    assert ov.needs_review("PLUGIN   bundled bar is new (enabled); review, then snapshot-bundled")
    assert ov.needs_review("PLUGIN   bundled bar is gone; review, then snapshot-bundled")
    assert not ov.needs_review("PLUGIN   bundled bar is enabled, inventory says disabled")
    assert not ov.needs_review("PLUGIN   qqbot should be disabled but is enabled")
    assert not ov.needs_review("MISSING  cron.proactive")


def test_restore_command_is_exact_and_releases_last():
    cmd = up.restore_command("agora/upgrades/X")
    assert cmd.startswith('rsync -a -c --delete ')
    for d in up.BACKUP_EXCLUDES:
        assert f"--exclude=/{d}/" in cmd
    assert "hermes-agent" not in cmd and "installs" not in cmd  # full copy: checkout and envs come back too
    assert cmd.endswith(f'rm -f "$HOME/{ov.GATEWAY_HOLD}"')
