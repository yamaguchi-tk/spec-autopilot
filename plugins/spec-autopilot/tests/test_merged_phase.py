"""phase が merged の spec（範囲が「マージ・デプロイ・QA まで」で、merge の後 qa が通るまで）を Stop hook と SessionStart が見る（R13・R14）。
本番の入口（hooks/stop.sh、hooks/session_start.py）から回す。守る glob（test_min_*.py）の外のファイル。"""
import json
import os
import subprocess
import sys

from test_min_fixtures import PLUGIN, edit_state, green, head, repo, spec_text  # noqa: F401（repo は fixture）
from test_goal_loop import DEPLOY_AREA
from test_hooks_entry import payload_of, stop_sh

SCOPE = "マージ・デプロイ・QA まで"
SESSION_START = PLUGIN / "hooks" / "session_start.py"


def merged(repo, wait=None):
    """wait は待ちの sha（"head" なら今の HEAD。green の中で HEAD が進むので、呼ぶ側では引けない）。"""
    d = green(repo, text=spec_text(scope=SCOPE) + DEPLOY_AREA)
    extra = {"wait": {"kind": "deploy", "sha": head(repo) if wait == "head" else wait, "at": 1.0}} if wait else {}
    edit_state(d, phase="merged", merged={"sha": head(repo), "at": 1.0}, **extra)
    return d


def session_start(root):
    r = subprocess.run([sys.executable, str(SESSION_START)], input=json.dumps({"cwd": str(root)}), cwd=root,
                       capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


def test_stop_sh_blocks_a_merged_spec_with_the_qa_command_when_no_deploy_wait_is_recorded(repo):
    d = merged(repo)
    r, answer = stop_sh(repo, payload_of(repo))
    assert r.returncode == 0
    assert answer["decision"] == "block" and f"autopilot.py qa {d}" in answer["reason"]


def test_stop_sh_does_not_block_a_merged_spec_while_the_deploy_wait_is_recorded_for_the_head(repo):
    merged(repo, wait="head")
    r, answer = stop_sh(repo, payload_of(repo))
    assert r.returncode == 0 and answer is None


def test_stop_sh_blocks_a_merged_spec_again_when_the_deploy_wait_is_for_another_head(repo):
    d = merged(repo, wait="0" * 40)
    _, answer = stop_sh(repo, payload_of(repo))
    assert answer["decision"] == "block" and f"autopilot.py qa {d}" in answer["reason"]


def test_stop_sh_lets_a_done_spec_end_after_qa_passed(repo):
    d = merged(repo)
    edit_state(d, phase="done")
    _, answer = stop_sh(repo, payload_of(repo))
    assert answer is None


def test_session_start_lists_a_merged_spec_with_the_qa_command_within_800_chars(repo):
    d = merged(repo)
    text = session_start(repo)
    assert f"autopilot.py qa {d}" in text and d.name in text
    assert len(text) <= 800
