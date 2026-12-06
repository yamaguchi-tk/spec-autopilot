"""記録だけの PR（変えたファイルが全部 docs/specs・docs/adr の下）のマージを、デプロイの確かめの「最後のマージ」に数えない（Issue #343）。"""
import time

import pytest

from test_autopilot import make_done, repo, run, state  # noqa: F401（repo は fixture）
from test_deploy_failure import deploy, local_spec
from test_rollback import base_commit, broken, rollback_pr  # noqa: F401
from test_overnight import awaits, deploy_ok, full_spec, gh, git_head, merged_pr, night  # noqa: F401（gh は fixture）


def docs_pr(head, sha, files, changed=None):
    """merged_pr に、gh pr view --json files,changedFiles の形（path・changeType）を足したもの。files は [(path, changeType)]。"""
    pr = merged_pr(head, sha)
    pr["out"]["files"] = [{"path": p, "additions": 1, "deletions": 0, "changeType": c} for p, c in files]
    pr["out"]["changedFiles"] = len(files) if changed is None else changed
    return pr


DOCS = [("docs/specs/2026-12-06-x/qa.md", "MODIFIED"), ("docs/adr/2026-12-06-x.md", "ADDED")]
CODE = [("plugins/spec-autopilot/scripts/deploy.py", "MODIFIED")]


def merge(repo, gh, d, pr, sha, files, changed=None):
    gh.answers("pr view", [docs_pr(git_head(repo), sha, files, changed)])
    r = night(repo, "merged", str(d), "--pr", str(pr))
    assert r.returncode == 0, r.stdout + r.stderr


def await_deploy(repo, gh, d):
    gh.answers("run list", [deploy_ok()])
    r = night(repo, "await", str(d), "--kind", "deploy", "--interval", "0")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("files, changed, expected", [
    (DOCS, None, True),
    (DOCS + CODE, None, False),
    ([("docs/specs/x/spec.md", "RENAMED")], None, False),  # src/x を docs/specs の下へ移した PR（gh は移動先の path だけを返す）
    (DOCS, 3, False),  # gh の files は件数に上限があり、changedFiles と数が違えば記録だけと決めない
], ids=["docs-only", "docs-and-code", "renamed-into-docs", "files-fewer-than-changed"])
def test_merged_marks_only_a_docs_specs_only_pr_as_records_only(repo, gh, files, changed, expected):
    d = full_spec(repo)
    make_done(repo, d)
    merge(repo, gh, d, 7, "m1", files, changed)
    assert bool(state(d)["merges"][0].get("records_only")) is expected


def test_merged_without_files_is_a_normal_merge(repo, gh):
    d = full_spec(repo)
    make_done(repo, d)
    gh.answers("pr view", [merged_pr(git_head(repo), "m1")])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    assert "records_only" not in state(d)["merges"][0]


def qa_with_evidence(repo, d, tmp_path):
    time.sleep(0.02)
    ev = tmp_path / "qa-evidence.txt"
    ev.write_text("posted to #bot-test and saw the reply\n", encoding="utf-8")
    assert night(repo, "qa", str(d), "--evidence", str(ev), "--smoke", "pass").returncode == 0
    (d / "evidence" / "R2.txt").write_text("- commit: m1\n- 結果: Confirmed\n$ post #bot-test\nR2 checked in #bot-test after the deploy\n",
                                           encoding="utf-8")


def test_check_keeps_the_deploy_evidence_and_smoke_of_the_merge_before_a_records_only_merge(repo, gh, tmp_path):
    d = full_spec(repo)
    make_done(repo, d)
    merge(repo, gh, d, 7, "m1", CODE)
    await_deploy(repo, gh, d)
    qa_with_evidence(repo, d, tmp_path)
    assert run(repo, "check", str(d)).returncode == 0
    merge(repo, gh, d, 8, "m2", DOCS)  # 記録だけの PR。デプロイの workflow は起動しない
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout


def test_await_deploy_waits_for_the_merge_before_a_records_only_merge(repo, gh, tmp_path):
    d = full_spec(repo)
    make_done(repo, d)
    merge(repo, gh, d, 7, "m1", CODE)
    merge(repo, gh, d, 8, "m2", DOCS)
    await_deploy(repo, gh, d)
    assert awaits(d)[-1]["sha"] == "m1"  # 待つ commit は記録だけでない最後のマージ
    qa_with_evidence(repo, d, tmp_path)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout


def test_check_still_asks_for_the_deploy_when_the_last_merge_is_not_records_only(repo, gh):
    d = local_spec(repo)
    merge(repo, gh, d, 7, "m1", CODE)
    await_deploy(repo, gh, d)
    merge(repo, gh, d, 8, "m2", CODE)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "最後のマージの commit のデプロイの成功を確かめていない" in r.stdout


def test_await_deploy_uses_the_last_merge_when_every_merge_is_records_only(repo, gh):
    d = local_spec(repo)
    merge(repo, gh, d, 7, "m1", DOCS)
    merge(repo, gh, d, 8, "m2", DOCS)
    await_deploy(repo, gh, d)
    assert awaits(d)[-1]["sha"] == "m2"


def test_a_deploy_park_survives_a_records_only_merge(repo, gh):
    d = local_spec(repo)
    merge(repo, gh, d, 7, "m1", CODE)
    assert night(repo, "park", str(d), "--kind", "deploy", "--op", "deploy", "--reason", "差分の外").returncode == 0
    merge(repo, gh, d, 8, "m2", DOCS)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout
    merge(repo, gh, d, 9, "m3", CODE)  # コードを含むマージの後は、積み直すまで免除しない
    assert run(repo, "check", str(d)).returncode == 1


def smoke_pass(repo, d, tmp_path):
    time.sleep(0.02)
    ev = tmp_path / "smoke.txt"
    ev.write_text("checked the unchanged behaviour in production\n", encoding="utf-8")
    assert night(repo, "qa", str(d), "--evidence", str(ev), "--smoke", "pass").returncode == 0


@pytest.mark.parametrize("records_only_between", [False, True], ids=["control-no-records-only", "records-only-merge-before-the-park"])
def test_a_parked_failed_deploy_with_a_passing_smoke_confirms_production_across_a_records_only_merge(repo, gh, tmp_path, records_only_between):
    d = full_spec(repo)  # デプロイ後の要件がある spec
    make_done(repo, d)
    deploy(repo, gh, d, 1, "m1", "failure")
    if records_only_between:
        merge(repo, gh, d, 8, "m2", DOCS)
    assert night(repo, "park", str(d), "--kind", "deploy", "--op", "deploy", "--reason", "差分の外").returncode == 0
    smoke_pass(repo, d, tmp_path)
    r = run(repo, "check", str(d))
    assert "本番を smoke で確かめていない" not in r.stdout, r.stdout


@pytest.mark.parametrize("records_only_between", [False, True], ids=["control-no-records-only", "records-only-merge-before-the-park"])
def test_a_command_started_deploy_park_does_not_count_the_merge_before_a_records_only_merge(repo, gh, records_only_between):
    d = full_spec(repo, **{"デプロイの起動": "コマンド: make deploy"})
    make_done(repo, d)
    merge(repo, gh, d, 7, "m1", CODE)
    if records_only_between:
        merge(repo, gh, d, 8, "m2", DOCS)
    assert night(repo, "park", str(d), "--kind", "deploy", "--op", "deploy", "--reason", "夜はデプロイしない").returncode == 0
    r = run(repo, "check", str(d))
    assert "本番を smoke で確かめていない" not in r.stdout, r.stdout


def production_line(repo, d):
    return night(repo, "report", str(d)).stdout.splitlines()[2]


def test_production_stays_confirmed_when_a_records_only_merge_follows_a_passing_smoke(repo, gh, tmp_path):
    d = full_spec(repo)  # デプロイ後の要件がある spec
    make_done(repo, d)
    merge(repo, gh, d, 7, "m1", CODE)
    await_deploy(repo, gh, d)
    smoke_pass(repo, d, tmp_path)
    assert "本番: 確かめた" in production_line(repo, d)
    merge(repo, gh, d, 8, "m2", DOCS)
    assert "本番: 確かめた" in production_line(repo, d)  # 記録だけのマージは本番を変えない
    assert "本番を smoke で確かめていない" not in run(repo, "check", str(d)).stdout


def test_production_stays_restored_when_a_records_only_merge_follows_a_confirmed_rollback(repo, gh, tmp_path):
    d = full_spec(repo)
    sha = broken(repo, gh, d, tmp_path)
    head = rollback_pr(repo, gh, sha)
    gh.answers("pr view", [docs_pr(head, head, CODE)])
    assert night(repo, "merged", str(d), "--pr", "8", "--rollback", "--reason", "smoke が落ちた").returncode == 0
    await_deploy(repo, gh, d)
    smoke_pass(repo, d, tmp_path)
    assert "本番: 戻して確かめた" in production_line(repo, d)
    merge(repo, gh, d, 9, "m3", DOCS)
    assert "本番: 戻して確かめた" in production_line(repo, d)
