"""R8: 0.2.0 の plugin の構成。agents は 3 体、hooks は Stop・UserPromptSubmit・SessionStart だけ、外した工程の script と hook が無い。"""
import json
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REMOVED_SCRIPTS = {  # 照合役・advice-checker・梯子・変異テスト・反証探し役・軽量フロー・大きさの判定・playbook・park・夜の見回りの script
    "ladder.py", "light.py", "light_rules.py", "lineup.py", "watch.py", "morning.py", "overnight.py", "playbooks.py", "deploy.py",
    "advisor_approval.py", "heard.py", "review_rules.py", "preflight.py", "premises.py", "rootcause.py", "undecided.py", "waits.py",
    "outside.py", "handbook.py", "stats.py"}


def test_agents_are_only_the_implementer_the_reviewer_and_the_fable_advisor():
    assert sorted(p.name for p in (PLUGIN / "agents").glob("*.md")) == ["autopilot-implementer.md", "autopilot-reviewer.md", "fable-advisor.md"]


def test_hooks_json_has_only_stop_user_prompt_submit_and_session_start():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert sorted(hooks) == ["SessionStart", "Stop", "UserPromptSubmit"]


def test_scripts_have_none_of_the_removed_scripts_and_hooks_have_no_agent_gate():
    assert not sorted(REMOVED_SCRIPTS & {p.name for p in (PLUGIN / "scripts").glob("*.py")})
    assert not (PLUGIN / "hooks" / "agent_gate.py").exists()
    assert not (PLUGIN / "references" / "playbooks").exists()
