"""#421 R2: 記録が 1 つの側だけにあるときの wait_state の値は、その側が transcript と同じ session id でも別の id でも同じ（6 形 + 1）。"""
import pytest

from agent_copies_421 import BIG, FINISHED, OWN, RUNNING, SMALL, copy
from test_autopilot import interim, launched, load_stop, transcript

FORMS = {
    "running": (dict(body=SMALL, ago=0), "timer"),
    "jsonl-is-old": (dict(body=SMALL, ago=3600), None),
    "finished-after-the-launch": (dict(body=SMALL, ago=0, meta=FINISHED), None),
    "interim-notice-came-last": (dict(body=SMALL, ago=0, meta=FINISHED, interim=True), "timer"),
    "no-record-anywhere": (dict(body=None, ago=None, meta=None), None),
    "no-meta-json-but-a-new-jsonl": (dict(body=BIG, ago=0, meta=None), None),
    "unreadable-meta-json-but-a-new-jsonl": (dict(body=BIG, ago=0, meta="{"), None),
}


@pytest.mark.parametrize("side", [OWN, "elsewhere"])
@pytest.mark.parametrize("form", FORMS)
def test_wait_state_gives_the_same_value_for_a_record_under_the_same_or_another_session_id(tmp_path, form, side):
    kw, want = FORMS[form]
    rows = [launched("a1", ago=300)] + ([interim("a1")] if kw.get("interim") else [])
    path = transcript(tmp_path, *rows)
    copy(path, side, kw["body"], kw["ago"], **{k: v for k, v in kw.items() if k == "meta"})
    assert load_stop().wait_state({"transcript_path": str(path)}) == want
