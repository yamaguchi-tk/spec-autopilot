"""#250: state.json に CLI の引数で渡した自由文と証拠のパスを書く入口は、repo の root・ホームを `<repo>`・`~` に替えて書く。
利用する repo では、追ったままの state.json が commit されうるため。入口（CLI）から確かめる。"""
import json
import time

import pytest

from test_advisor_approval import PREFIX, blocked_spec, both_ran  # noqa: F401
from test_autopilot import init_spec, make_done, repo, run, state, user_says  # noqa: F401（repo は fixture）
from test_goal import large_goal, goal_approve
from test_light import light
from test_overnight import full_spec, gh, merged_pr, night  # noqa: F401（gh は fixture）
from test_rollback import base_commit, broken, merged_and_deployed, rollback_pr


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def no_local_path(text, repo, home):
    return all(str(p) not in text for p in (repo, repo.resolve(), home, home.resolve()))


def evidence_in(base, name, text):
    time.sleep(0.02)
    f = base / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


def test_block_masks_the_repo_and_home_paths_in_reason_and_evidence(repo, home):
    d = init_spec(repo)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    r = run(repo, "block", str(d), "--req", "R1", "--reason", f"{repo}/core.js と {home}/notes.md が食い違う",
            "--evidence", f"{repo}/log.txt:3 と {home}/.cache/x")
    assert r.returncode == 0, r.stdout + r.stderr
    b = state(d)["blocked"]
    assert b["reason"] == "<repo>/core.js と ~/notes.md が食い違う", b["reason"]
    assert b["evidence"] == "<repo>/log.txt:3 と ~/.cache/x", b["evidence"]
    assert no_local_path(json.dumps(b, ensure_ascii=False), repo, home)


def test_block_masks_the_repo_and_home_paths_in_no_rollback(repo, home, gh, tmp_path):
    d = full_spec(repo)
    broken(repo, gh, d, tmp_path)
    r = run(repo, "block", str(d), "--req", "R2", "--reason", "x", "--evidence", "y",
            "--no-rollback", f"{repo}/rollback.sh が {home}/key を読む")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["blocked"]["no_rollback"] == "<repo>/rollback.sh が ~/key を読む"


@pytest.mark.parametrize("where", ["repo", "home"])
def test_qa_masks_the_evidence_path_and_a_second_run_is_already_recorded(repo, home, gh, tmp_path, where):
    d = full_spec(repo)
    base_commit(repo)
    make_done(repo, d)
    merged_and_deployed(repo, gh, d)
    f = evidence_in(d / "evidence" if where == "repo" else home, "qa.txt", "$ run\nok\n")
    r = night(repo, "qa", str(d), "--evidence", str(f), "--smoke", "pass")
    assert r.returncode == 0, r.stdout + r.stderr
    runs = state(d)["qa_runs"]
    want = "<repo>/" if where == "repo" else "~/"
    assert len(runs) == 1 and runs[0]["evidence"].startswith(want) and no_local_path(runs[0]["evidence"], repo, home), runs
    again = night(repo, "qa", str(d), "--evidence", str(f), "--smoke", "pass")
    assert again.returncode == 0 and "qa: 記録済み" in again.stdout, again.stdout + again.stderr
    assert len(state(d)["qa_runs"]) == 1


@pytest.mark.parametrize("where", ["repo", "home"])
def test_rolled_back_masks_evidence_and_reason_and_refuses_the_same_evidence_again(repo, home, gh, tmp_path, where):
    d = full_spec(repo, **{"ロールバック": "コマンド: ./rollback.sh"})
    broken(repo, gh, d, tmp_path)
    f = evidence_in(d / "evidence" if where == "repo" else home, "rb.txt", "$ ./rollback.sh\nok\n")
    reason = f"smoke が落ちた（{repo}/log と {home}/log を見た）"
    r = night(repo, "rolled-back", str(d), "--evidence", str(f), "--reason", reason)
    assert r.returncode == 0, r.stdout + r.stderr
    rb = state(d)["rolled_back"]
    want = "<repo>/" if where == "repo" else "~/"
    assert len(rb) == 1 and rb[0]["evidence"].startswith(want), rb
    assert rb[0]["reason"] == "smoke が落ちた（<repo>/log と ~/log を見た）", rb[0]["reason"]
    assert no_local_path(json.dumps(rb, ensure_ascii=False), repo, home)
    again = night(repo, "rolled-back", str(d), "--evidence", str(f), "--reason", reason)  # 同じ証拠・同じ更新の時刻は記録済み
    assert again.returncode != 0 and "記録済み" in (again.stdout + again.stderr), again.stdout + again.stderr
    assert len(state(d)["rolled_back"]) == 1


def approved(repo):
    d = init_spec(repo)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    return d


def test_wait_masks_the_repo_and_home_paths_in_reason(repo, home):
    d = approved(repo)
    r = run(repo, "wait", str(d), "--reason", f"{repo}/a.md か {home}/b.md か決めてほしい")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["wait"]["reason"] == "<repo>/a.md か ~/b.md か決めてほしい"


def test_fail_masks_the_repo_and_home_paths_in_evidence(repo, home):
    d = approved(repo)
    r = run(repo, "fail", str(d), "--req", "R1", "--from", "qa", "--evidence", f"{repo}/out.txt と {home}/err.txt")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["fails"]["R1"][0]["evidence"] == "<repo>/out.txt と ~/err.txt"


def test_park_masks_op_and_reason_and_a_second_park_of_the_same_op_is_already_recorded(repo, home):
    d = full_spec(repo, "マージまで")
    make_done(repo, d)
    args = ("park", str(d), "--kind", "merge", "--op", f"gh pr merge 7 --repo {repo}", "--reason", f"{home}/token が読めない")
    assert night(repo, *args).returncode == 0
    p = state(d)["parked"]
    assert len(p) == 1 and p[0]["op"] == "gh pr merge 7 --repo <repo>" and p[0]["reason"] == "~/token が読めない", p
    again = night(repo, *args)
    assert again.returncode == 0 and "記録済み" in again.stdout, again.stdout + again.stderr
    assert len(state(d)["parked"]) == 1


def test_merged_rollback_masks_the_repo_and_home_paths_in_reason(repo, home, gh, tmp_path):
    d = full_spec(repo)
    sha = broken(repo, gh, d, tmp_path)
    head = rollback_pr(repo, gh, sha)
    gh.answers("pr view", [merged_pr(head, head)])
    r = night(repo, "merged", str(d), "--pr", "8", "--rollback", "--reason", f"{repo}/log と {home}/log で smoke が落ちた")
    assert r.returncode == 0, r.stdout + r.stderr
    m = state(d)["merges"][-1]
    assert m.get("rollback") and m["reason"] == "<repo>/log と ~/log で smoke が落ちた", m


# --- #254: 承認の要約（approved_by・goal.by）も伏せる ---

def summary(repo, home):
    return f"{repo}/docs/a.md と {home}/notes.md を読んで OK"


MASKED_SUMMARY = "<repo>/docs/a.md と ~/notes.md を読んで OK"


def test_approve_masks_the_repo_and_home_paths_in_by(repo, home):
    d = init_spec(repo)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", summary(repo, home))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["approved_by"] == MASKED_SUMMARY
    assert no_local_path(json.dumps(state(d), ensure_ascii=False), repo, home)


def test_approve_queue_masks_the_repo_and_home_paths_in_by(repo, home):
    d = init_spec(repo)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", summary(repo, home), "--queue")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["approved_by"] == MASKED_SUMMARY


def test_approve_goal_masks_the_repo_and_home_paths_in_goal_by(repo, home):
    d = large_goal(repo)
    r = goal_approve(repo, d, summary(repo, home))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["goal"]["by"] == MASKED_SUMMARY


def test_approve_by_advisor_masks_the_path_after_the_advisor_mark_and_status_still_says_advisor(repo, home):
    d = blocked_spec(repo)
    both_ran(asked=d)
    r = run(repo, "approve", str(d), "--by", f"{repo}/docs/a.md を直した", "--by-advisor")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["approved_by"] == PREFIX + "<repo>/docs/a.md を直した"
    assert "承認者: 相談役" in run(repo, "status", str(d)).stdout


def test_light_approve_masks_the_repo_and_home_paths_in_source_and_keeps_the_light_mark(repo, home):
    d = init_spec(repo)
    r = light(repo, "approve", str(d), "--source", f"{repo}/issue.md と {home}/req.md の依頼")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["approved_by"] == "軽量フロー（人の承認なし）: <repo>/issue.md と ~/req.md の依頼"
