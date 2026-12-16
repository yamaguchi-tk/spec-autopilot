"""進展の無いまま同じ理由で止め続けない Stop hook（docs/specs/2026-12-16-stop-hook-idle-loop）。本番の入口（hooks/stop.sh）から回す。
実例: 実装中の spec があるフォルダを共有した別のセッションを、commit も state.json も変わらないまま 20 回以上止め続けた（2026-12-16）。"""
import os
from pathlib import Path

import pytest

from test_hooks_entry import payload_of, stop_sh
from test_min_fixtures import NAME, approved, commit, edit_state, make_spec, repo  # noqa: F401（repo は fixture）


def stop(root, **extra):
    r, answer = stop_sh(root, payload_of(root, **extra))
    assert r.returncode == 0
    return answer


def blocks(answer):
    return bool(answer) and answer.get("decision") == "block"


def released(answer):
    return bool(answer) and "decision" not in answer and bool(answer.get("systemMessage"))


@pytest.mark.parametrize("active", [True, False])
def test_r1_the_same_session_is_released_from_the_second_stop_without_progress(repo, active):
    approved(repo)
    assert blocks(stop(repo))
    assert [released(stop(repo, stop_hook_active=active)) for _ in range(3)] == [True] * 3


def test_r1_a_merged_spec_is_released_from_the_second_stop(repo):
    edit_state(approved(repo), phase="merged")
    assert blocks(stop(repo))
    assert released(stop(repo, stop_hook_active=True))


def test_r1_an_unreadable_state_json_is_released_from_the_second_stop(repo):
    (make_spec(repo) / "state.json").write_text("{", encoding="utf-8")
    assert blocks(stop(repo))
    assert released(stop(repo, stop_hook_active=True))


def test_r2_a_new_commit_blocks_once_more(repo):
    approved(repo)
    stop(repo)
    commit(repo, {"more.py": "y = 1\n"})
    assert blocks(stop(repo, stop_hook_active=True))


def test_r2_a_changed_state_json_blocks_once_more(repo):
    d = approved(repo)
    stop(repo)
    edit_state(d, reviews=[{"high": 1, "head": "x", "at": 1.0}])
    assert blocks(stop(repo, stop_hook_active=True))


def test_r2_a_changed_unreadable_state_json_blocks_once_more(repo):
    d = make_spec(repo)
    (d / "state.json").write_text("{", encoding="utf-8")
    stop(repo)
    (d / "state.json").write_text("[", encoding="utf-8")
    assert blocks(stop(repo, stop_hook_active=True))


def test_r2_another_unfinished_spec_blocks_once_more(repo):
    d = approved(repo)
    stop(repo)
    other = d.parent / "2026-01-02-other"
    other.mkdir()
    (other / "state.json").write_text((d / "state.json").read_text(encoding="utf-8"), encoding="utf-8")
    answer = stop(repo, stop_hook_active=True)
    assert blocks(answer) and NAME in answer["reason"] and other.name in answer["reason"]


def test_r3_another_session_is_still_blocked_once(repo):
    edit_state(approved(repo), session=None)  # 進めている会話の記録が無い spec は、どの会話も止める
    stop(repo)
    assert blocks(stop(repo, session_id="s2"))
    assert blocks(stop(repo, session_id="s3", stop_hook_active=True))


@pytest.mark.parametrize("session", [None, "", "../x", 5])
def test_r4_a_missing_or_malformed_session_id_always_blocks(repo, session):
    approved(repo)
    assert all(blocks(stop(repo, session_id=session, stop_hook_active=True)) for _ in range(3))


def test_r4_a_broken_record_blocks(repo):
    approved(repo)
    stop(repo)
    for f in (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions").glob("*"):
        f.write_bytes(b"\xff\x00")
    assert blocks(stop(repo, stop_hook_active=True))


def test_r4_a_record_that_cannot_be_written_always_blocks(repo, tmp_path, monkeypatch):
    approved(repo)
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(blocker))
    assert all(blocks(stop(repo, stop_hook_active=True)) for _ in range(3))
