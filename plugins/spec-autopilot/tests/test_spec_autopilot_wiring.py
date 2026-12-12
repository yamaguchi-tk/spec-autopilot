"""spec-autopilot の配線を確かめる。

- manifest と marketplace.json の name・description がそろっている
- command が `references/<名前>.md` の形で指すファイルが、plugin の中に実在する
"""
import json
import re
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
MANIFEST = PLUGIN / ".claude-plugin" / "plugin.json"
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"
COMMANDS = sorted((PLUGIN / "commands").glob("*.md"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_has_semver_and_name():
    manifest = _load(MANIFEST)
    assert manifest["name"] == "spec-autopilot"
    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", manifest["version"])


def test_marketplace_entry_matches_manifest():
    market = _load(MARKETPLACE)
    entries = [p for p in market["plugins"] if p["name"] == "spec-autopilot"]
    assert len(entries) == 1, "marketplace.json に spec-autopilot がちょうど 1 件ない"
    entry = entries[0]
    assert entry["source"] == "./plugins/spec-autopilot"
    assert entry["description"] == _load(MANIFEST)["description"]


def test_commands_exist():
    assert COMMANDS, "commands/ に command が無い"


@pytest.mark.parametrize("command", COMMANDS, ids=lambda p: p.name)
def test_referenced_files_exist(command):
    refs = set(re.findall(r"references/[A-Za-z0-9_/-]+\.md", command.read_text(encoding="utf-8")))
    missing = sorted(r for r in refs if not (PLUGIN / r).is_file())
    assert not missing, f"{command.name} が指す実在しないファイル: {missing}"


def test_hooks_json_points_to_existing_scripts():
    hooks = _load(PLUGIN / "hooks" / "hooks.json")["hooks"]
    commands = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert commands, "hooks.json に hook が無い"
    for command in commands:
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", command):
            assert (PLUGIN / rel).is_file(), f"hooks.json が指す {rel} が無い"


def test_version_is_raised_past_0_1_56():
    """範囲: plugin.json の版数が前の版（0.1.56）を超えたことを確かめる
    想定する脅威: 事故（版数の上げ忘れ・下げ間違い）だけ
    やらないこと: marketplace.json と挙動を変えること"""
    v = _load(MANIFEST)["version"]
    assert tuple(int(x) for x in v.split(".")) > (0, 1, 56)


def test_version_is_0_2_0_for_the_minimal_harness():
    assert _load(MANIFEST)["version"] == "0.2.0"
