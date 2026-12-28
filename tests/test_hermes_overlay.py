from pathlib import Path

from ruamel.yaml import YAML

from agora import hermes_overlay as ho

BASELINE = ho.AGENT_DIR / "baseline" / "config.v1.0.0.yaml"


def merged_baseline() -> str:
    data = ho.round_trip_yaml().load(BASELINE.read_text())
    ho.merge(data, ho.load_plain(ho.OVERLAY))
    return ho.dump(data)


def test_noop_round_trip_keeps_hermes_file_intact():
    text = BASELINE.read_text()
    assert ho.dump(ho.round_trip_yaml().load(text)) == text


def test_overlay_on_baseline_verifies_clean():
    live = YAML(typ="safe").load(merged_baseline())
    assert ho.drift(live, ho.load_plain(ho.OVERLAY)) == []


def test_overlay_keeps_comments_and_untouched_keys():
    merged = merged_baseline()
    assert "# Nudge the agent to create skills after complex tasks." in merged
    live = YAML(typ="safe").load(merged)
    base = YAML(typ="safe").load(BASELINE.read_text())
    overlay = ho.load_plain(ho.OVERLAY)
    for key in base.keys() - overlay.keys():
        assert live[key] == base[key], key


def test_merge_is_idempotent():
    once = merged_baseline()
    data = ho.round_trip_yaml().load(once)
    ho.merge(data, ho.load_plain(ho.OVERLAY))
    assert ho.dump(data) == once


def test_drift_reports_missing_and_different():
    overlay = {"agent": {"max_turns": 60}, "curator": {"enabled": False}, "skills": {"disabled": ["a", "b"]}}
    live = {"agent": {}, "curator": {"enabled": 0}, "skills": {"disabled": ["b", "a"]}}
    assert ho.drift(live, overlay) == [
        "MISSING  agent.max_turns",
        "DIFFERS  curator.enabled: expected False, found 0",
    ]


def test_drift_mapping_replaced_by_scalar():
    assert ho.drift({"memory": None}, {"memory": {"nudge_interval": 0}}) == [
        "DIFFERS  memory: expected a mapping, found None"
    ]


def test_unlisted():
    assert ho.unlisted({"a", "b", "new"}, ["a"], ["b"]) == ["new"]


def test_overlay_skill_lists_do_not_overlap():
    overlay, inv = ho.load_plain(ho.OVERLAY), ho.load_plain(ho.INVENTORY)
    disabled = set(overlay["skills"]["disabled"])
    assert not disabled & set(inv["skills"]["keep"])
    assert not disabled & set(inv["skills"]["essential"])  # Hermes ignores these silently


def _p(name, status, source="bundled"):
    return {"name": name, "status": status, "source": source}


def test_plugin_problems():
    inv = {"plugins": {"keep": ["mine"], "bundled": {"web-x": "enabled", "old": "enabled", "dup": "enabled"}}}
    overlay = {"plugins": {"disabled": ["qqbot"]}}
    entries = [
        _p("web-x", "not enabled"),          # status changed
        _p("brand-new", "enabled"),          # new bundled
        _p("dup", "enabled"), _p("dup", "enabled"),  # listed twice, consistent: fine
        _p("qqbot", "enabled", "catalog"),   # should be disabled
        _p("mine", "enabled", "git"),        # kept
        _p("stray", "enabled", "catalog"),   # unlisted
    ]
    assert ho.plugin_problems(entries, inv, overlay) == [
        "PLUGIN   bundled brand-new is new (enabled); review, then snapshot-bundled",
        "PLUGIN   bundled old is gone; review, then snapshot-bundled",
        "PLUGIN   bundled web-x is not enabled, inventory says enabled",
        "PLUGIN   qqbot should be disabled but is enabled",
        "PLUGIN   stray is installed but neither kept nor disabled",
    ]


def test_plugin_listed_twice_with_different_status():
    _, _, problems = ho.plugin_states([_p("fal", "enabled"), _p("fal", "disabled")])
    assert problems == ["PLUGIN   fal is listed twice with different status"]


def test_local_overlay_merges_over_committed(tmp_path, monkeypatch):
    local = tmp_path / "config.local.yaml"
    local.write_text('webapp:\n  public_url: "https://host.example.ts.net"\n')
    monkeypatch.setattr(ho, "OVERLAY_LOCAL", local)
    merged = ho.load_overlay()
    assert merged["webapp"]["public_url"] == "https://host.example.ts.net"
    assert merged["webapp"]["enabled"] is True  # committed keys survive the local merge
    assert merged["model"] == ho.load_plain(ho.OVERLAY)["model"]


def test_local_overlay_optional(tmp_path, monkeypatch):
    monkeypatch.setattr(ho, "OVERLAY_LOCAL", tmp_path / "absent.yaml")
    assert ho.load_overlay() == ho.load_plain(ho.OVERLAY)


def _machine_ok_sections(want: dict) -> dict[str, str]:
    import json
    entry = {"id": "coder-local", **{f: want[f] for f in ho.REGISTRY_FIELDS}}
    return {
        "registry": json.dumps({"connections": [{"id": "local", "kind": "local"}, entry]}),
        "key": f"600\n{want['key_fingerprint']}",
        "hostkey": want["host_key_fingerprint"],
        "hop": "coder\nopencode v2.6.4",
        "alias": "coder",
    }


def test_machine_checks_pass_on_recorded_state():
    want = ho.load_plain(ho.MACHINES)["coder-local"]
    assert ho.machine_problems_from("coder-local", want, _machine_ok_sections(want), "v2.6.4") == []


def test_machine_checks_catch_each_drift():
    import json
    want = ho.load_plain(ho.MACHINES)["coder-local"]
    s = _machine_ok_sections(want)
    reg = json.loads(s["registry"])
    reg["connections"][1]["agentExec"] = False
    s.update(registry=json.dumps(reg), key="644\nSHA256:other", hostkey="", hop="exit 255", alias="exit 255")
    problems = ho.machine_problems_from("coder-local", want, s, "v2.6.4")
    text = "\n".join(problems)
    assert "agentExec" in text and "mode is 644" in text and "fingerprint differs" in text
    assert "host key" in text and "hop" in text and "ssh alias" in text
    assert len(problems) == 6


def test_machine_missing_from_registry():
    want = ho.load_plain(ho.MACHINES)["coder-local"]
    s = _machine_ok_sections(want) | {"registry": '{"connections": []}'}
    assert ho.machine_problems_from("coder-local", want, s, "v2.6.4") == [
        "MACHINE  coder-local is not in ~/.hermes/gateway-connections.json (hermes machines add …)"]


def test_parse_sections():
    assert ho.parse_sections("noise\n@@a\n1\n2\n@@b\n\n@@c\nx\n") == {"a": "1\n2", "b": "", "c": "x"}


GH_LOCK_FIXTURE = {"binary_sha256": "abc", "binary": "/Users/hermes/.local/opt/gh/v9/bin/gh",
                   "symlink": "/Users/hermes/.local/bin/gh"}
GH_OK = {"sha": "abc", "link": "/Users/hermes/.local/opt/gh/v9/bin/gh", "auth": "ok", "store": "600",
         "match": "same", "helper": "!/Users/hermes/.local/bin/gh auth git-credential"}


def test_gh_ok():
    assert ho.gh_problems_from(GH_OK, GH_LOCK_FIXTURE) == []


def test_gh_drift_and_rotation():
    bad = {**GH_OK, "sha": "zzz", "auth": "not logged in", "store": "644", "match": "differs", "helper": ""}
    problems = ho.gh_problems_from(bad, GH_LOCK_FIXTURE)
    assert len(problems) == 5 and all(p.startswith("GH ") for p in problems)
    assert any("rotate both" in p for p in problems)


def test_gh_missing_sections():
    assert len(ho.gh_problems_from({}, GH_LOCK_FIXTURE)) == 6
