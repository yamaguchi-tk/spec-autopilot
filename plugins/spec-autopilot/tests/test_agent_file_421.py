"""#421: Stop hook の待ちの判定と anomalies が、同じ project の全 session id の側にある agent の記録の写しのうち、いちばん大きいもの
（host が書いた中身がいちばん新しい）を 1 つの規則で読む。終わった時刻は、中身が同じ meta.json の写しのうち更新がいちばん古いもの。"""
import json
from pathlib import Path

import pytest

from agent_copies_421 import BIG, FINISHED, OWN, RUNNING, SMALL, copy, row_text
from test_anomalies import agent_rows, approve_rows, launch_as, launched_as, on_desktop, reply, say
from test_autopilot import approved, launched, load_stop, repo, stop_hook, transcript  # noqa: F401（repo は fixture）

import transcript as tr  # noqa: E402（tests のヘルパ関数 transcript と名前が重なるので別名）


def waits(tmp_path, copies):
    path = transcript(tmp_path, launched("a1", ago=300))
    for c in copies:
        copy(path, *c)
    return load_stop().wait_state({"transcript_path": str(path)})


# 側, jsonl の中身, jsonl の更新（秒前）
R1_FORMS = {
    "record-only-under-another-session-id": ([("other", BIG, 0)], "timer"),
    "own-copy-is-old-and-another-side-is-new": ([(OWN, SMALL, 3600), ("other", BIG, 0)], "timer"),
    "first-of-two-other-sides-by-name-is-old": ([("a-side", SMALL, 3600), ("b-side", BIG, 0)], "timer"),
    "small-copy-written-later-does-not-keep-an-old-big-record-alive": ([("other", BIG, 3600), (OWN, SMALL, 0)], None),
    "big-record-stays-alive-while-a-small-copy-is-newer": ([("other", BIG, 60), (OWN, SMALL, 0)], "timer"),
}


@pytest.mark.parametrize("form", R1_FORMS)
def test_wait_state_reads_the_biggest_copy_of_the_agent_record_wherever_it_is(tmp_path, form):
    copies, want = R1_FORMS[form]
    assert waits(tmp_path, copies) == want


def test_stop_hook_blocks_with_the_timer_hint_when_the_agent_record_is_kept_only_under_another_session_id(repo, tmp_path):
    approved(repo)
    path = transcript(tmp_path, launched("a1", ago=300))
    copy(path, "other", BIG, 0)
    r = stop_hook(repo, {"transcript_path": str(path)})
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["decision"] == "block" and load_stop().TIMER_HINT in out["reason"]


def spy_globs(monkeypatch):
    calls = []
    real = Path.glob

    def spy(self, pattern, *a, **k):
        calls.append(pattern)
        return real(self, pattern, *a, **k)

    monkeypatch.setattr(Path, "glob", spy)
    return lambda: sum("subagents" in p for p in calls)


def test_wait_state_globs_the_project_once_for_200_agents_whose_records_are_under_another_session_id(tmp_path, monkeypatch):
    path = transcript(tmp_path, *[launched(f"a{i}", tool=f"toolu_{i}", ago=300) for i in range(200)])
    for i in range(200):  # 最後の 1 つだけが生きている（前の 199 を全部見る）
        copy(path, "other", SMALL, 0 if i == 199 else 3600, agent=f"a{i}")
    globs = spy_globs(monkeypatch)
    assert load_stop().wait_state({"transcript_path": str(path)}) == "timer"
    assert globs() == 1


def utterance_rows():
    return [*approve_rows(), *on_desktop(launched_as("g1", False, ago=7300)), reply("進めています"), say("並列で進めて", ago=30)]


def asks(path):
    return tr.anomalies(path)["承認後に人へ問い"]


def test_anomalies_globs_the_project_once_for_200_agents_whose_records_are_under_another_session_id(tmp_path, monkeypatch):
    launches = [r for i in range(200) for r in launch_as(f"g{i}", "spec-autopilot:autopilot-implementer", True, f"a{i}", ago=300)]
    path = transcript(tmp_path, *approve_rows(), *launches, reply("進めています"), say("並列で進めて", ago=30))
    for i in range(200):  # a0 だけが走っている。ほかは発言より前に終わっている
        if i == 0:
            copy(path, "other", row_text(5), 0, agent="a0")
        else:
            copy(path, "other", None, None, meta=FINISHED, meta_ago=3600, agent=f"a{i}")
    globs = spy_globs(monkeypatch)
    assert asks(path) == 0
    assert globs() == 1


def test_wait_state_treats_a_finished_meta_under_another_session_id_as_the_end_when_it_is_the_biggest_copy(tmp_path):
    assert waits(tmp_path, [(OWN, SMALL, 0), ("other", None, None, FINISHED, 0)]) is None


def test_wait_state_dates_the_end_by_the_oldest_copy_with_the_same_content_not_by_the_time_it_was_copied(tmp_path):
    """起動（300 秒前）より前に書いた finished を、起動の後に写し直した。終わった時刻は写した時刻でなく、いちばん古い写しの時刻。"""
    assert waits(tmp_path, [("a-side", SMALL, 0, FINISHED, 0), ("b-side", SMALL, 0, FINISHED, 3600)]) == "timer"


def test_anomalies_counts_the_human_when_the_finished_meta_under_another_session_id_is_before_the_turn(tmp_path):
    path = transcript(tmp_path, *utterance_rows())
    agent_rows(path, "a1", 10)  # 自分の側は、終わっていない meta.json と新しい行
    copy(path, "other", None, None, meta=FINISHED, meta_ago=3600)
    assert asks(path) == 1


def test_anomalies_dates_the_end_by_the_oldest_copy_of_the_same_finished_meta(tmp_path):
    path = transcript(tmp_path, *utterance_rows())
    copy(path, "a-side", SMALL, 0, FINISHED, 0)
    copy(path, "b-side", SMALL, 0, FINISHED, 3600)  # 写した時刻は新しいが、終わったのは発言より前
    assert asks(path) == 1


def test_anomalies_does_not_count_the_human_while_the_newest_record_under_another_session_id_is_being_written(tmp_path):
    path = transcript(tmp_path, *utterance_rows())
    agent_rows(path, "a1", 3600)  # 自分の側の写しは古い
    copy(path, "other", row_text(2) + row_text(1), 0)
    assert asks(path) == 0
