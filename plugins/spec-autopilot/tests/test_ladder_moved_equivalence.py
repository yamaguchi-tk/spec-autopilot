"""ladder.py から呼び出し元へ移した report_lines（morning.py）・unrecorded_review（overnight.py）・raise_reason（autopilot.py）を、
変える前の実装（ladder_before.py）と同じ入力で突き合わせる。passed_reqs・group_by_task は report_lines を通して確かめる。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import autopilot  # noqa: E402
import ladder  # noqa: E402
import ladder_before  # noqa: E402
import morning  # noqa: E402
import overnight  # noqa: E402
from test_ladder_equivalence import REPORT  # noqa: E402

D = Path("docs/specs/x")

# 名前: state
REVIEW_STATES = {
    "no_launch_record": {"reviews": [{"at": 5}]},
    "no_review_no_launch": {},
    "launch_without_review": {"review_launches": [3]},
    "launch_after_review": {"review_launches": [3, 9], "reviews": [{"at": 5}]},
    "review_after_launch": {"review_launches": [3], "reviews": [{"at": 5}]},
    "review_same_time_as_launch": {"review_launches": [5], "reviews": [{"at": 5}]},
    "none_values": {"review_launches": None, "reviews": None},
}


@pytest.mark.parametrize("name", REPORT)
def test_morning_report_lines_match_the_original(name):
    raises, reviews, rows = REPORT[name]
    assert morning.report_lines(raises, reviews, rows) == ladder_before.report_lines(raises, reviews, rows)


@pytest.mark.parametrize("name", REVIEW_STATES)
def test_overnight_unrecorded_review_matches_the_original(name):
    s = REVIEW_STATES[name]
    assert overnight.unrecorded_review(D, s) == ladder_before.unrecorded_review(D, s)


def test_overnight_unrecorded_review_stops_when_launch_is_after_review():
    assert "評価役を起動したのに結果が記録されていない" in overnight.unrecorded_review(D, REVIEW_STATES["launch_after_review"])
    assert overnight.unrecorded_review(D, REVIEW_STATES["review_after_launch"]) is None


@pytest.mark.parametrize("streak", [0, 1, 2, 3, 4])
def test_autopilot_raise_reason_matches_the_original(streak):
    assert autopilot.raise_reason(streak, 2, 3) == ladder_before.raise_reason(streak, 2, 3)


def test_autopilot_raise_reason_rework_and_investigate_and_neither():
    assert autopilot.raise_reason(3, 2, 3) == "作り直し"
    assert autopilot.raise_reason(2, 2, 3) == "原因調査"
    assert autopilot.raise_reason(1, 2, 3) is None
    assert autopilot.raise_reason(3, 3, 3) == "作り直し"  # 同じ値なら作り直しが先


def test_the_five_functions_are_no_longer_defined_in_ladder():
    for name in ("report_lines", "passed_reqs", "group_by_task", "unrecorded_review", "raise_reason"):
        assert not hasattr(ladder, name)
    assert callable(morning.passed_reqs) and callable(morning.group_by_task)
