"""state.json への同時の書き込み: 同時に走る autopilot.py が、お互いの記録を消さない（ロックの中で読み直し、変えた分だけを当てる）。"""
import subprocess
import sys

from test_min_fixtures import AUTOPILOT, approved, repo, state  # noqa: F401（repo は fixture）


def test_concurrent_reviews_all_stay_in_state_json(repo):
    d = approved(repo)
    procs = [subprocess.Popen([sys.executable, str(AUTOPILOT), "review", str(d), "--high", "0"], cwd=repo, stdout=subprocess.DEVNULL) for _ in range(8)]
    assert [p.wait() for p in procs] == [0] * 8
    s = state(d)
    assert len(s["reviews"]) == 8 and s["phase"] == "building" and s["approved_by"] == "human"
