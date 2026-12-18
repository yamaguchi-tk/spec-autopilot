"""done_at のある spec でも、承認の後に合意の節（範囲を含む）が変わっていれば、Stop hook と起動の hook の対象に残る（評価役の mid の指摘）。"""
import test_min_fixtures
from test_min_fixtures import commit, hook_said, runs, stop_hook
from test_pr_only_done import done_pr_only, session_start

repo = test_min_fixtures.repo  # fixture を、この module からも使えるようにする


def test_done_spec_whose_scope_was_widened_without_reapproval_is_still_covered(repo):
    d = done_pr_only(repo)
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- 範囲: PR まで", "- 範囲: マージまで"), encoding="utf-8")
    commit(repo, {}, "範囲を広げる")
    _, answer = stop_hook(repo)
    assert answer and answer["decision"] == "block" and "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]
    assert d.name in session_start(repo)


def test_prompts_are_counted_for_a_done_spec_whose_scope_was_widened_without_reapproval(repo):
    d = done_pr_only(repo)
    assert hook_said(repo).returncode == 0
    assert not [r for r in runs("prompt") if d.name in r["spec"]]  # done のままなら数えない
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- 範囲: PR まで", "- 範囲: マージまで"), encoding="utf-8")
    assert hook_said(repo).returncode == 0
    assert [r for r in runs("prompt") if d.name in r["spec"]]
