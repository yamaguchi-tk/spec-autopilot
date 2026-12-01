"""R1（cna-2-outside-resume）: 自走中に外の原因で止めた spec（block --outside）を、spec が承認のときと同じなら、人の発言なしに resume で自走へ戻す。入口（CLI）から通して確かめる。"""
import json
import time

from test_advisor_approval import both_ran, by_advisor
from test_autopilot import approved, repo, run, state, user_says  # noqa: F401


def block(repo, d, *extra):
    time.sleep(0.02)
    r = run(repo, "block", str(d), "--req", "R1", "--reason", "差分の外のテストが赤い", "--evidence", "ci", *extra)
    assert r.returncode == 0, r.stdout + r.stderr
    return r


def outside(repo, d):
    return block(repo, d, "--outside")


def edit(d, old, new):
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    time.sleep(0.02)


def test_resume_returns_an_outside_block_to_building_without_a_human_utterance(repo):
    d = approved(repo)
    outside(repo, d)
    assert state(d)["blocked"]["req"] == "R1"
    r = run(repo, "resume", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("resume: 自走に戻る")  # transcript.py の RESUME_OUT に当たる形
    s = state(d)
    assert s["phase"] == "building" and s["blocked"] is None
    assert s["paused_sec"] > 0  # block から resume までは予算から外す
    moved = s["history"][-1]
    assert moved["phase"] == "blocked" and moved["blocked"]["req"] == "R1"
    assert not moved.get("approved_at")  # runlog が active_min を二重に数えない


def test_second_outside_block_in_the_same_approval_round_is_not_resumed(repo):
    d = approved(repo)
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0
    outside(repo, d)
    r = run(repo, "resume", str(d))
    assert r.returncode != 0
    assert state(d)["phase"] == "blocked"


def test_human_reapproval_resets_the_outside_count(repo):
    d = approved(repo)
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode != 0
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "外の原因が消えた").returncode == 0
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0
    assert state(d)["phase"] == "building"


def test_advisor_reapproval_resets_the_outside_count(repo):
    d = approved(repo)
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0
    outside(repo, d)
    edit(d, "休憩中に遊べる", "休憩中に手軽に遊べる")
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0


def test_resume_refuses_an_outside_block_after_spec_md_changed(repo):
    d = approved(repo)
    outside(repo, d)
    edit(d, "Enter で再開できる", "Space で再開できる")
    r = run(repo, "resume", str(d))
    assert r.returncode != 0
    assert state(d)["phase"] == "blocked"


def test_resume_refuses_an_outside_block_after_the_scope_section_changed(repo):
    d = approved(repo)
    outside(repo, d)
    edit(d, "- 範囲: PR まで", "- 範囲: マージまで")
    assert run(repo, "resume", str(d)).returncode != 0
    assert state(d)["phase"] == "blocked"


def test_resume_refuses_an_outside_block_recorded_with_no_rollback(repo):
    d = approved(repo)
    outside(repo, d)
    s = state(d)
    s["blocked"]["no_rollback"] = "本番が戻せない"  # 本番が良くないまま block した記録の形（cmd_block が gate のときに足す）
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    assert run(repo, "resume", str(d)).returncode != 0
    assert state(d)["phase"] == "blocked"


def test_resume_refuses_a_block_without_outside(repo):
    d = approved(repo)
    block(repo, d)
    assert run(repo, "resume", str(d)).returncode != 0
    assert state(d)["phase"] == "blocked"


def test_resume_refuses_an_outside_block_without_a_recorded_scope_hash(repo):
    d = approved(repo)
    outside(repo, d)
    s = state(d)
    s.pop("scope_sha256")  # この版より前に承認した spec
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    assert run(repo, "resume", str(d)).returncode != 0


def test_outside_block_from_wait_returns_to_wait_and_the_next_resume_needs_a_human(repo):
    d = approved(repo)
    assert run(repo, "wait", str(d), "--reason", "確認").returncode == 0
    outside(repo, d)
    before = state(d).get("paused_sec", 0)
    r = run(repo, "resume", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "wait" and s["wait"]["reason"] == "確認"
    assert s.get("paused_sec", 0) == before  # wait の resume が wait.at から足す
    assert run(repo, "resume", str(d)).returncode != 0
    user_says(repo)
    assert run(repo, "resume", str(d)).returncode == 0
    assert state(d)["phase"] == "building"


def test_block_output_and_status_point_to_resume_only_for_a_resumable_outside_block(repo):
    d = approved(repo)
    r = outside(repo, d)
    st = run(repo, "status", str(d)).stdout
    for text in (r.stdout, st):
        assert "resume" in text and "--by-advisor" not in text
    assert run(repo, "resume", str(d)).returncode == 0
    r = outside(repo, d)  # 2 回目: resume は断るので、今の承認し直しの案内
    st = run(repo, "status", str(d)).stdout
    for text in (r.stdout, st):
        assert "autopilot.py resume" not in text and "resume で戻" not in text
    assert "--by-advisor" in r.stdout
    assert "人の返事" in st or "--by-advisor" in st


def test_block_without_outside_keeps_the_reapproval_guidance(repo):
    d = approved(repo)
    r = block(repo, d)
    assert "resume" not in r.stdout and "--by-advisor" in r.stdout
    assert "resume" not in run(repo, "status", str(d)).stdout


def test_outside_block_after_reapproval_of_a_block_from_wait_returns_to_building_not_to_the_old_wait(repo):
    # wait から block した後の承認し直しで、前の巡の wait の記録を持ち越さない（持ち越すと、次の resume が building でなく古い wait に戻す）
    d = approved(repo)
    assert run(repo, "wait", str(d), "--reason", "確認").returncode == 0
    block(repo, d)
    assert state(d)["wait"]["reason"] == "確認"
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "承認し直した").returncode == 0
    assert state(d).get("wait") is None
    outside(repo, d)
    assert run(repo, "resume", str(d)).returncode == 0
    assert state(d)["phase"] == "building"
