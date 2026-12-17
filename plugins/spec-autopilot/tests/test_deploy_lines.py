"""docs/specs/2026-12-18-deploy-qa-loop の R3。範囲が「マージ・デプロイ・QA まで」のとき、`lint` と新しい合意の `approve` は、`- デプロイの起動:` が無い・空・「なし」で始まる spec と、
`- デプロイの確かめ:` が無い・空・`.yml`・`.yaml` で終わらない名前（表示名、ファイル名との混在）を含む spec を ERROR にし、どの行をどう直すかを出す。
ほかの範囲の spec は止めない。承認済みの合意（state の agreement_sha256 が今の合意と同じ）の承認し直しと、lock・check・merge・qa は、古い書き方のままでも止めない。"""
import os
import re
import sys
import time
from pathlib import Path

import pytest

from test_min_fixtures import commit, edit_state, implemented, locked, make_spec, out, repo, reviewed, run, say, state  # noqa: F401（repo は fixture）
from test_min_qa import FILES, SCOPE, qa_repo, qa_text, set_runs  # noqa: F401（qa_repo は fixture）

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ruler  # noqa: E402

PUSH = "マージで自動（push の workflow）"
LAUNCH, VERIFY = "デプロイの起動", "デプロイの確かめ"
TAIL = re.compile(r"^- デプロイの起動:.*\n- デプロイの確かめ:.*\n?\Z", re.M)
GOOD_LAUNCH = {"自動": PUSH, "手で起動": "手で起動する（workflow_dispatch）"}
BAD_LAUNCH = {"行が無い": None, "空": "", "なしだけ": "なし", "なし（理由）": "なし（マージした commit で QA）", "無しで始まる": "なしにする"}
BAD_VERIFY = {"行が無い": None, "空": "", "表示名": "deploy", "ファイル名と表示名の混在": "deploy.yml、Smoke Test", "拡張子が違う": "deploy.yaml.bak", "yml でない": "deploy.json"}
GOOD_VERIFY = {"yml": "deploy.yml", "yaml": "deploy.yaml", "複数": "deploy.yml、smoke.yaml"}


def text_with(launch=PUSH, verify="deploy.yml", scope=SCOPE):
    """範囲が scope の spec。launch・verify が None ならその行を書かない。"""
    base = qa_text(["python3 qa_mark.py m"]).replace(SCOPE, scope)
    base = TAIL.sub("", base)
    base = base.rstrip("\n") + "\n"
    return base + ("" if launch is None else f"- {LAUNCH}: {launch}\n") + ("" if verify is None else f"- {VERIFY}: {verify}\n")


def make(repo, text):
    return make_spec(repo, text=text, files=FILES)


def approve_by(repo, d, by):
    if by == "--by-advisor":
        (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
        later = time.time() + 100
        os.utime(d / "advisor.md", (later, later))
        return run(repo, "approve", str(d), by)
    say(d)
    return run(repo, "approve", str(d), by, "human")


def assert_told(r, line):
    """ERROR で、どの行かを名指しする（文言の細部には依存しない）。"""
    assert r.returncode == 1 and "ERROR" in out(r) and line in out(r) and "Traceback" not in out(r), out(r)
    if line == VERIFY:
        assert ".yml" in out(r), out(r)


def not_approved(d):
    return not (d / "state.json").exists() or state(d).get("phase") != "building"


@pytest.mark.parametrize("launch", BAD_LAUNCH.values(), ids=BAD_LAUNCH.keys())
def test_r3_lint_refuses_a_launch_line_that_does_not_wait_for_the_deploy(repo, launch):
    assert_told(run(repo, "lint", str(make(repo, text_with(launch=launch)))), LAUNCH)


@pytest.mark.parametrize("verify", BAD_VERIFY.values(), ids=BAD_VERIFY.keys())
def test_r3_lint_refuses_a_verify_line_without_workflow_file_names(repo, verify):
    assert_told(run(repo, "lint", str(make(repo, text_with(verify=verify)))), VERIFY)


@pytest.mark.parametrize("launch", GOOD_LAUNCH.values(), ids=GOOD_LAUNCH.keys())
@pytest.mark.parametrize("verify", GOOD_VERIFY.values(), ids=GOOD_VERIFY.keys())
def test_r3_lint_passes_a_launch_line_and_workflow_file_names(repo, launch, verify):
    r = run(repo, "lint", str(make(repo, text_with(launch=launch, verify=verify))))
    assert r.returncode == 0 and "ERROR" not in out(r), out(r)


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
@pytest.mark.parametrize("launch", BAD_LAUNCH.values(), ids=BAD_LAUNCH.keys())
def test_r3_approve_refuses_a_new_agreement_with_a_launch_line_that_does_not_wait(repo, launch, by):
    d = make(repo, text_with(launch=launch))
    assert_told(approve_by(repo, d, by), LAUNCH)
    assert not_approved(d)


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
@pytest.mark.parametrize("verify", BAD_VERIFY.values(), ids=BAD_VERIFY.keys())
def test_r3_approve_refuses_a_new_agreement_with_a_verify_line_without_file_names(repo, verify, by):
    d = make(repo, text_with(verify=verify))
    assert_told(approve_by(repo, d, by), VERIFY)
    assert not_approved(d)


@pytest.mark.parametrize("verify", GOOD_VERIFY.values(), ids=GOOD_VERIFY.keys())
def test_r3_approve_accepts_workflow_file_names(repo, verify):
    d = make(repo, text_with(verify=verify))
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and state(d)["phase"] == "building", out(r)


@pytest.mark.parametrize("scope", ["マージまで", "PR まで"])
@pytest.mark.parametrize("launch,verify", [("なし（マージした commit で QA）", ""), (None, None), ("なし", "deploy")], ids=["なしと空", "行が無い", "なしと表示名"])
def test_r3_other_scopes_are_not_stopped_by_the_deploy_lines(repo, scope, launch, verify):
    d = make(repo, text_with(launch=launch, verify=verify, scope=scope))
    r = run(repo, "lint", str(d))
    assert r.returncode == 0 and "ERROR" not in out(r), out(r)
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and state(d)["phase"] == "building", out(r)


OLD = {"なしと空": ("なし（マージした commit で QA）", ""), "表示名": (PUSH, "deploy"), "行が無い": (None, None)}


def approved_in_the_old_way(repo, mark, launch, verify):
    """新しい書き方で承認・lock した後に、古い書き方へ書き換え、承認した合意の sha を今の spec に合わせる（前の版で承認した spec を模す）。"""
    good = text_with().replace("qa_mark.py m", f"qa_mark.py {mark}")
    d = locked(repo, text=good, files=FILES)
    old = text_with(launch=launch, verify=verify).replace("qa_mark.py m", f"qa_mark.py {mark}")
    (d / "spec.md").write_text(old, encoding="utf-8")
    sha = ruler.agreement_sha(old)
    edit_state(d, agreement_sha256=sha, human_agreement_sha256=sha)
    return d


@pytest.mark.parametrize("launch,verify", OLD.values(), ids=OLD.keys())
def test_r3_an_approved_agreement_in_the_old_way_is_reapproved_without_a_new_error(repo, tmp_path, launch, verify):
    d = approved_in_the_old_way(repo, tmp_path / "mark", launch, verify)
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and "ERROR" not in out(r) and state(d)["phase"] == "building", out(r)


def test_r3_an_agreement_changed_in_the_old_way_is_refused_on_approve(repo, tmp_path):
    d = approved_in_the_old_way(repo, tmp_path / "mark", "なし（マージした commit で QA）", "")
    f = d / "spec.md"
    f.write_text(f.read_text(encoding="utf-8").replace("動作 B1", "動作 B1 を変えた"), encoding="utf-8")
    r = approve_by(repo, d, "--by")
    assert_told(r, LAUNCH)
    assert state(d)["agreement_sha256"] != ruler.agreement_sha(f.read_text(encoding="utf-8"))


@pytest.mark.parametrize("launch,verify", OLD.values(), ids=OLD.keys())
def test_r3_lock_check_merge_and_qa_are_not_stopped_by_the_old_way(qa_repo, tmp_path, launch, verify):
    mark = tmp_path / "qa-marker"
    d = approved_in_the_old_way(qa_repo, mark, launch, verify)
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")  # lock の打ち直しに要る
    later = time.time() + 100
    os.utime(d / "advisor.md", (later, later))
    r = run(qa_repo, "lock", str(d))
    assert r.returncode == 0 and "ERROR" not in out(r), out(r)
    implemented(qa_repo, d)
    reviewed(qa_repo, d)
    for sub in ("check", "merge"):
        r = run(qa_repo, sub, str(d))
        assert r.returncode == 0 and "ERROR" not in out(r), out(r)
    (d / "qa.md").write_text("- B1: 満たす\n", encoding="utf-8")
    os.utime(d / "qa.md", (later, later))
    set_runs(("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0 and state(d)["phase"] == "done" and mark.exists(), out(r)
