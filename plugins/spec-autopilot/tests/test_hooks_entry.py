"""評価役の指摘の再現。Stop hook を本番の入口（hooks/stop.sh）から回し、壊れた入力でも黙って終えさせないこと（R5）と、
UserPromptSubmit hook の記録から `approve --by human` まで通ること（R2）。守る glob（test_min_*.py）の外のファイル。"""
import json
import os
import subprocess
import time

from test_min_fixtures import SESSION, USER_PROMPT, PLUGIN, approved, edit_state, make_spec, out, repo, run, spec_text, state, commit, head  # noqa: F401（repo は fixture）
import sys

STOP_SH = PLUGIN / "hooks" / "stop.sh"


def stop_sh(root, payload):
    r = subprocess.run(["sh", str(STOP_SH)], input=payload, cwd=root, capture_output=True, text=True, env=dict(os.environ))
    return r, (json.loads(r.stdout) if r.stdout.strip() else None)


def payload_of(root, **extra):
    return json.dumps({"session_id": SESSION, "cwd": str(root), "stop_hook_active": False, **extra})


def test_stop_sh_blocks_and_names_the_file_when_state_json_is_cut_off(repo):
    d = make_spec(repo)
    (d / "state.json").write_text('{"phase": "building", "approved_at": 1', encoding="utf-8")
    r, answer = stop_sh(repo, payload_of(repo))
    assert r.returncode == 0
    assert answer["decision"] == "block" and "state.json" in answer["reason"] and d.name in answer["reason"]


def test_stop_sh_blocks_when_the_payload_is_not_json(repo):
    approved(repo)
    r, answer = stop_sh(repo, "not json")
    assert r.returncode == 0
    assert answer["decision"] == "block" and "判定を出せなかった" in answer["reason"]


def test_stop_sh_lets_a_continuing_stop_go_when_it_cannot_decide(repo):
    make_spec(repo)
    r, answer = stop_sh(repo, payload_of(repo, stop_hook_active=True, cwd=5))
    assert r.returncode == 0 and answer is not None and "decision" not in answer and "systemMessage" in answer
    r, answer = stop_sh(repo, payload_of(repo, cwd=5))
    assert answer["decision"] == "block" and "判定を出せなかった" in answer["reason"]


def test_stop_sh_still_blocks_a_stale_spec_with_the_check_command(repo):
    d = approved(repo)
    _, answer = stop_sh(repo, payload_of(repo))
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"]


def test_stop_sh_stays_silent_in_a_repo_with_no_spec(repo):
    r, answer = stop_sh(repo, payload_of(repo))
    assert r.returncode == 0 and answer is None


def prompt_hook(session=SESSION):
    subprocess.run([sys.executable, str(USER_PROMPT)], input=json.dumps({"session_id": session, "prompt": "進めて"}), capture_output=True, text=True, check=True, env=dict(os.environ))


def test_approve_by_human_passes_after_user_prompt_hook_recorded_a_later_prompt(repo):
    d = make_spec(repo)
    time.sleep(0.05)
    prompt_hook()
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 0, out(r)
    assert state(d)["approved_by"] == "human"


def test_approve_by_human_refuses_when_the_recorded_prompt_is_older_than_spec_md(repo):
    prompt_hook()
    time.sleep(0.05)
    d = make_spec(repo)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "発言" in out(r)
    assert not (d / "state.json").exists()


def test_approve_by_human_refuses_when_the_hook_never_recorded_a_prompt(repo):
    d = make_spec(repo)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "記録が無い" in out(r)


def test_setup_exclude_line_run_in_a_worktree_makes_git_ignore_state_json(repo):
    from test_min_fixtures import git
    text = (PLUGIN / "commands" / "setup.md").read_text(encoding="utf-8")
    line = next(l for l in text.splitlines() if l.startswith("printf ") and "info/exclude" in l)
    wt = repo.parent / "wt"
    git(repo, "worktree", "add", "-q", "-b", "feature", str(wt))
    assert "worktrees" in git(wt, "rev-parse", "--git-dir")
    d = wt / "docs" / "specs" / "x"
    d.mkdir(parents=True)
    (d / "state.json").write_text("{}", encoding="utf-8")
    subprocess.run(["sh", "-c", line], cwd=wt, check=True)
    exclude = wt / git(wt, "rev-parse", "--git-path", "info/exclude")
    once = exclude.read_text(encoding="utf-8")
    subprocess.run(["sh", "-c", line], cwd=wt, check=True)
    assert exclude.read_text(encoding="utf-8") == once  # 2 回打っても行が重ならない
    r = subprocess.run(["git", "check-ignore", "-q", "docs/specs/x/state.json"], cwd=wt)
    assert r.returncode == 0
    assert "state.json" not in git(wt, "status", "--porcelain", "-uall")


def test_stop_sh_releases_an_unreadable_state_json_path_from_the_second_stop(repo):
    (make_spec(repo) / "state.json").mkdir()  # 中身を読み出せない形（権限が無いときも同じ OSError の道）
    assert stop_sh(repo, payload_of(repo))[1]["decision"] == "block"
    _, answer = stop_sh(repo, payload_of(repo))
    assert "decision" not in answer and "変わっていない" in answer["systemMessage"]


def test_stop_sh_keeps_the_record_of_each_session_when_two_sessions_alternate(repo):
    edit_state(approved(repo), session=None)  # 進めている会話の記録が無い spec は、どの会話も止める
    answers = [stop_sh(repo, payload_of(repo, session_id=s))[1] for s in ("s1", "s2", "s1", "s2")]
    assert ["decision" in a for a in answers] == [True, True, False, False]
    assert all("変わっていない" in a["systemMessage"] for a in answers[2:])
