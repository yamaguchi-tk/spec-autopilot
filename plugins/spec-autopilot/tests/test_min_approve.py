"""R2: `autopilot.py approve` は人の発言（記録が spec.md の最後の変更より後）か fable-advisor の `承認: 可` のときだけ承認を記録する。"""
import os
import time

from test_min_fixtures import SESSION, approve, make_spec, out, repo, run, say, spec_text, state  # noqa: F401（repo は fixture）


def not_approved(d):
    return not (d / "state.json").exists() or state(d).get("phase") != "building"


def test_approve_by_human_records_the_approval_when_the_prompt_is_after_the_last_spec_change(repo):
    d = make_spec(repo)
    r = approve(repo, d)
    s = state(d)
    assert r.returncode == 0, out(r)
    assert s["phase"] == "building" and s["approved_by"] == "human" and s["approved_at"] > 0 and len(s["agreement_sha256"]) == 64 and s["human_agreement_sha256"] == s["agreement_sha256"]


def test_approve_by_human_refuses_a_prompt_older_than_the_last_spec_change(repo):
    d = make_spec(repo)
    say(d, offset=-5)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "ERROR" in out(r)
    assert not_approved(d)


def test_approve_by_human_refuses_when_no_prompt_is_recorded(repo):
    d = make_spec(repo)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "ERROR" in out(r)
    assert not_approved(d)


def test_approve_by_human_refuses_a_spec_edited_after_the_prompt(repo):
    d = make_spec(repo)
    say(d)
    later = time.time() + 100
    os.utime(d / "spec.md", (later, later))
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and not_approved(d)


def test_approve_by_advisor_records_the_approval_when_advisor_md_has_the_approval_line(repo):
    d = make_spec(repo)
    (d / "advisor.md").write_text("所見\n承認: 可\n", encoding="utf-8")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building" and state(d)["approved_by"] == "advisor"


def test_approve_by_advisor_refuses_a_missing_or_negative_advisor_record(repo):
    d = make_spec(repo)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1 and "ERROR" in out(r) and not_approved(d)
    (d / "advisor.md").write_text("承認: 不可\n", encoding="utf-8")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1 and not_approved(d)


def test_approve_by_advisor_does_not_read_the_advice_checker_record(repo):
    d = make_spec(repo)
    (d / "advisor.md").write_text("判定: 反証なし\n", encoding="utf-8")  # 承認: 可 が無ければ、advice-checker の判定があっても通さない
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 1
    (d / "advisor.md").write_text("判定: 反証あり\n承認: 可\n", encoding="utf-8")  # 最後の行が 承認: 可 なら、advice-checker の判定で止めない
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 0


def test_approve_refuses_without_by_even_when_a_prompt_and_an_advisor_record_exist(repo):
    d = make_spec(repo)
    say(d)
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
    r = run(repo, "approve", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and not_approved(d)


def test_approve_refuses_a_spec_that_fails_lint(repo):
    d = make_spec(repo, text=spec_text().replace("- R2: なし（目で見る）\n", ""))
    r = approve(repo, d)
    assert r.returncode == 1 and "R2" in out(r) and not_approved(d)
