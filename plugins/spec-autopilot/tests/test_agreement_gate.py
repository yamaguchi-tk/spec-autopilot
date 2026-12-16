"""合意の節の承認（docs/specs/2026-12-16-agree-on-goal-only）の、受入テスト（test_goal_loop.py）が数えない面。
人が承認した事実が advisor の承認し直しで消えないこと、節どうしの入れ替わりを区別すること、マージの後に新しいブランチへ移っても state.json が残ること、qa.md の「満たす」の読み方。"""
import os
import sys
import time

from test_goal_loop import advisor, goal_spec, merged_qa, put_spec, raw_state, rewrite, write_qa
from test_min_fixtures import PLUGIN, approved, git, make_spec, out, repo, run, say, state, stop_hook  # noqa: F401（repo は fixture）

sys.path.insert(0, str(PLUGIN / "scripts"))
import ruler  # noqa: E402


def newer_advisor(d):
    advisor(d, os.path.getmtime(d / "spec.md") + 10)


def test_advisor_cannot_change_the_agreement_after_re_approving_the_same_one_that_a_human_approved(repo):
    d = approved(repo, text=goal_spec())
    newer_advisor(d)
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 0  # 同じ合意のまま advisor が承認し直す
    assert state(d)["approved_by"] == "advisor"
    rewrite(d, lambda t: t.replace("## 目的\n", "## 目的\n- 追記: x\n", 1))
    newer_advisor(d)
    before = raw_state(d)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1, out(r)
    assert raw_state(d) == before
    say(d)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0
    newer_advisor(d)
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 0  # 人が今の合意を承認した後は、同じ合意の承認し直しが通る


def test_advisor_can_change_the_agreement_of_a_spec_that_no_human_approved(repo):
    d = make_spec(repo, text=goal_spec())
    newer_advisor(d)
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 0
    rewrite(d, lambda t: t.replace("## 目的\n", "## 目的\n- 追記: x\n", 1))
    newer_advisor(d)
    assert run(repo, "approve", str(d), "--by-advisor").returncode == 0


def test_agreement_sha_tells_apart_the_same_text_moved_between_two_sections():
    a = goal_spec().replace("## 目的\n足す。\n", "## 目的\n足す。\n").replace("## 課題\n今は足せない。\n", "## 課題\n")
    b = goal_spec().replace("## 目的\n足す。\n", "## 目的\n").replace("## 課題\n今は足せない。\n", "## 課題\n足す。\n")
    assert ruler.agreement_sha(a) != ruler.agreement_sha(b)


def test_agreement_sha_ignores_comments_and_the_sections_outside_the_agreement():
    text = goal_spec()
    assert ruler.agreement_sha(text) == ruler.agreement_sha(text.replace("## 目的\n", "## 目的\n<!-- 注 -->\n"))
    assert ruler.agreement_sha(text) == ruler.agreement_sha(text.replace("要件 R1", "別の言い方"))


def test_state_json_stays_when_the_branch_moves_to_a_new_one_after_the_merge_and_the_stop_hook_still_asks_for_qa(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    git(repo, "checkout", "-q", "-b", "next-pr", "main")
    assert state(d)["phase"] == "merged"
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and f"autopilot.py qa {d}" in answer["reason"] and f"autopilot.py lock {d}" in answer["reason"]


def test_qa_md_line_that_continues_the_satisfied_word_with_more_words_does_not_count(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    write_qa(d, "- B1: 満たす\n- B2: 満たすとは言えない\n", time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B2" in out(r), out(r)
    write_qa(d, "- B1: 満たす（理由: 保存された）\n- B2: 満たす。確かめた\n", time.time() + 200)
    assert run(repo, "qa", str(d)).returncode == 0
