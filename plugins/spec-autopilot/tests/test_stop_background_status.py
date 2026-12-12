"""背景のタスクの status が文字列でないとき（list・dict など）も、終わりの値ではないので走っているものとして数え、Stop hook は何も出さない（R1）。"""
import pytest

from test_min_fixtures import approved, repo  # noqa: F401（repo は fixture）
from test_stop_while_background import stop_with, task


@pytest.mark.parametrize("status", [["running"], {"state": "running"}, None, 1])
def test_r1_non_string_status_counts_as_running(repo, status):
    approved(repo)
    r, answer = stop_with(repo, [{"id": "a", "status": status}])
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "" and answer is None
    assert "Traceback" not in r.stderr


def test_r1_non_string_status_next_to_done_task_still_counts_as_running(repo):
    approved(repo)
    r, answer = stop_with(repo, [task("completed", 1), {"id": "b", "status": ["running"]}])
    assert r.returncode == 0, r.stderr
    assert answer is None
