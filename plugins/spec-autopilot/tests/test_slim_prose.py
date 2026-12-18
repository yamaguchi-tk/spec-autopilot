"""文書の字数の上限が、今の字数に近いこと（spec 2026-12-18-slim-prose の R1）。

各文書と SessionStart の文は字数 + 100 以下、合計は字数 + 300 以下。字数以上は test_context_budget が守る。
文書を足すときは、JSON の上限を足した字数に合わせて上げ、PR 本文に理由を書く。字数が減ったら上限も下げる。
"""
import json

from test_context_budget import LIMITS, TOTAL_KEY, counts

EACH_SLACK = 100
TOTAL_SLACK = 300


def _slack(name):
    return TOTAL_SLACK if name == TOTAL_KEY else EACH_SLACK


def _load():
    return counts(), json.loads(LIMITS.read_text(encoding="utf-8"))


def test_r1_every_limit_is_at_least_the_count():
    counted, limits = _load()
    problems = [f"{n}: 字数 {c} > 上限 {limits[n]}" for n, c in sorted(counted.items()) if c > limits[n]]
    assert not problems, "上限が字数に足りない:\n" + "\n".join(problems)


def test_r1_each_document_and_the_hook_limit_is_at_most_the_count_plus_100():
    counted, limits = _load()
    problems = [f"{n}: 上限 {limits[n]} > 字数 {c} + {EACH_SLACK}"
                for n, c in sorted(counted.items()) if n != TOTAL_KEY and limits[n] > c + EACH_SLACK]
    assert not problems, "上限が字数より 100 字を超えて大きい（上限を下げる）:\n" + "\n".join(problems)


def test_r1_total_limit_is_at_most_the_total_count_plus_300():
    counted, limits = _load()
    assert limits[TOTAL_KEY] <= counted[TOTAL_KEY] + TOTAL_SLACK, (
        f"合計の上限 {limits[TOTAL_KEY]} > 字数 {counted[TOTAL_KEY]} + {TOTAL_SLACK}（上限を下げる）")


def test_r1_limits_and_counts_have_the_same_keys():
    counted, limits = _load()
    assert set(counted) == set(limits), f"キーが合わない: {sorted(set(counted) ^ set(limits))}"
