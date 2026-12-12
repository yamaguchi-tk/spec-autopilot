"""Stop hook と SessionStart は、git が追跡している state.json を読まない（spec: docs/specs/2026-12-12-skip-tracked-state）。
テスト名の r1・r2・r3 が要件の番号。守るファイルで、lock の後に変えない。
"""
import json
import os
import shutil

from test_min_fixtures import NAME, approved, edit_state, git, repo, stop_hook  # noqa: F401（repo は fixture）
from test_session_start_errors import session_start

OTHER = "2026-01-02-other"


def track(root, d):
    """state.json を git の index に入れる（0.2.0 より前に追跡された記録の再現）。"""
    git(root, "add", "-f", "--", str(d / "state.json"))
    git(root, "commit", "-q", "-m", "state.json を追跡した")


def tracked(root, d):
    return bool(git(root, "ls-files", "--", str(d / "state.json")))


def fake_git_failing_on_ls_files(tmp_path, monkeypatch):
    """PATH の先頭に置く偽の git。ls-files だけ 128 で失敗し、ほかは本物に渡す。"""
    real = shutil.which("git")
    bin_dir = tmp_path / "fakegit"
    bin_dir.mkdir()
    script = bin_dir / "git"
    script.write_text(f'#!/bin/sh\nfor a in "$@"; do [ "$a" = ls-files ] && {{ echo "fatal: ls-files failed" >&2; exit 128; }}; done\nexec {real} "$@"\n', encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


def plain_dir_with_building_spec(tmp_path):
    """git の repo でない作業ディレクトリに、承認済み（building）の spec の state.json だけを置く。"""
    root = tmp_path / "plain"
    d = root / "docs" / "specs" / NAME
    d.mkdir(parents=True)
    (d / "state.json").write_text(json.dumps({"phase": "building", "approved_at": 1.0}), encoding="utf-8")
    return root


# ---- R1: 追跡している state.json は、phase・中身に関わらず読まない ----

def test_r1_stop_does_not_block_a_building_spec_whose_state_json_is_tracked(repo):
    d = approved(repo)
    assert stop_hook(repo)[1]["decision"] == "block"  # 追跡する前は、green が無いので block する
    track(repo, d)
    assert tracked(repo, d)
    r, answer = stop_hook(repo)
    assert r.returncode == 0 and answer is None


def test_r1_session_start_does_not_name_a_building_spec_whose_state_json_is_tracked(repo):
    d = approved(repo)
    assert d.name in session_start(repo)  # 追跡する前は名前が出る
    track(repo, d)
    assert d.name not in session_start(repo)


def test_r1_stop_does_not_block_a_merged_spec_whose_state_json_is_tracked(repo):
    d = approved(repo)
    edit_state(d, phase="merged")
    assert stop_hook(repo)[1]["decision"] == "block"  # 追跡する前は、qa を打つよう block する
    track(repo, d)
    assert stop_hook(repo)[1] is None


def test_r1_session_start_does_not_name_a_merged_spec_whose_state_json_is_tracked(repo):
    d = approved(repo)
    edit_state(d, phase="merged")
    assert d.name in session_start(repo)
    track(repo, d)
    assert d.name not in session_start(repo)


def test_r1_stop_does_not_block_when_the_tracked_state_json_is_unreadable(repo):
    d = approved(repo)
    (d / "state.json").write_text('{"phase": "building", "approved_at": 1', encoding="utf-8")  # 途中で切れた JSON
    r, answer = stop_hook(repo)
    assert answer["decision"] == "block" and "読めない" in answer["reason"]  # 追跡する前は、読めないと block する
    track(repo, d)
    r, answer = stop_hook(repo)
    assert r.returncode == 0 and answer is None


def test_r1_session_start_does_not_name_a_spec_when_the_tracked_state_json_is_unreadable(repo):
    d = approved(repo)
    (d / "state.json").write_text("[", encoding="utf-8")
    assert d.name in session_start(repo)
    track(repo, d)
    assert d.name not in session_start(repo)


def test_r1_stop_names_only_the_untracked_spec_when_a_tracked_one_sits_beside_it(repo):
    old = approved(repo)
    new = approved(repo, name=OTHER)
    track(repo, old)
    assert tracked(repo, old) and not tracked(repo, new)
    r, answer = stop_hook(repo)
    assert answer["decision"] == "block"
    assert str(new) in answer["reason"] and str(old) not in answer["reason"] and old.name not in answer["reason"]


def test_r1_session_start_names_only_the_untracked_spec_when_a_tracked_one_sits_beside_it(repo):
    old = approved(repo)
    new = approved(repo, name=OTHER)
    track(repo, old)
    text = session_start(repo)
    assert new.name in text and old.name not in text


# ---- R2: 追跡していない building の spec は、今の HEAD の check の記録が無ければ block する（前から通る） ----

def test_r2_stop_blocks_an_untracked_building_spec_that_has_no_green_at_the_head(repo):
    d = approved(repo)
    assert not tracked(repo, d)
    r, answer = stop_hook(repo)
    assert r.returncode == 0
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]


def test_r2_stop_still_blocks_the_untracked_spec_when_another_state_json_is_tracked(repo):
    old = approved(repo)
    new = approved(repo, name=OTHER)
    track(repo, old)
    answer = stop_hook(repo)[1]
    assert answer["decision"] == "block" and f"autopilot.py check {new}" in answer["reason"]


# ---- R3: git の repo でない・git ls-files が失敗するときは、どの state.json も追跡していないものとして読む（前から通る） ----

def test_r3_stop_reads_the_state_json_as_untracked_when_the_root_is_not_a_git_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(tmp_path / "home"))
    root = plain_dir_with_building_spec(tmp_path)
    r, answer = stop_hook(root)
    assert r.returncode == 0
    assert answer["decision"] == "block" and "判定を出せなかった" in answer["reason"]  # HEAD が引けない今の判定のまま


def test_r3_session_start_reads_the_state_json_as_untracked_when_the_root_is_not_a_git_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(tmp_path / "home"))
    root = plain_dir_with_building_spec(tmp_path)
    assert "状態を読めなかった（RuntimeError" in session_start(root)  # HEAD が引けない今の判定のまま


def test_r3_stop_blocks_a_tracked_spec_as_untracked_when_git_ls_files_fails(repo, tmp_path, monkeypatch):
    d = approved(repo)
    track(repo, d)
    fake_git_failing_on_ls_files(tmp_path, monkeypatch)
    r, answer = stop_hook(repo)
    assert r.returncode == 0
    assert answer["decision"] == "block" and f"autopilot.py check {d}" in answer["reason"]


def test_r3_session_start_names_a_tracked_spec_as_untracked_when_git_ls_files_fails(repo, tmp_path, monkeypatch):
    d = approved(repo)
    track(repo, d)
    fake_git_failing_on_ls_files(tmp_path, monkeypatch)
    assert d.name in session_start(repo)


def test_r3_stop_still_blocks_an_untracked_spec_when_git_ls_files_fails(repo, tmp_path, monkeypatch):
    d = approved(repo)
    fake_git_failing_on_ls_files(tmp_path, monkeypatch)
    answer = stop_hook(repo)[1]
    assert answer["decision"] == "block" and f"autopilot.py check {d}" in answer["reason"]
