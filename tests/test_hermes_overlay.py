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
