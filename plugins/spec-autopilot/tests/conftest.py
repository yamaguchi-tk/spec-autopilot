"""環境変数 SPEC_AUTOPILOT_TEST_SHARD=<i>/<n> のとき、収集したテストを nodeid で並べた順に n 個へ配り、i 番目だけを回す。

CI が job を n 本に分けるために使う。環境変数が無いか空なら全部を回す。
"""
import os
import re

import pytest

ENV = "SPEC_AUTOPILOT_TEST_SHARD"


def _parse_shard(value):
    m = re.fullmatch(r"(\d+)/(\d+)", value.strip())
    if m:
        i, n = int(m.group(1)), int(m.group(2))
        if n >= 1 and 1 <= i <= n:
            return i, n
    raise pytest.UsageError(
        f"{ENV}={value!r} は正しい形ではない。<i>/<n>（n は 1 以上、i は 1〜n の整数）で書く。例: 2/4"
    )


def pytest_configure(config):
    # 収集より前（xdist なら worker を起こす前）に形を検査し、1 本も回さずに止める
    value = os.environ.get(ENV, "")
    if value.strip():
        _parse_shard(value)


def pytest_collection_modifyitems(config, items):
    value = os.environ.get(ENV, "")
    if not value.strip():
        return
    i, n = _parse_shard(value)
    # 番号は nodeid で並べた順から取る。ランナーごとに収集の順が違っても（parametrize の値を
    # ファイルの一覧から作るテストなど）、同じ nodeid の集合なら同じ分け方になる。回す順は収集の順のまま
    rank = {id(item): r for r, item in enumerate(sorted(items, key=lambda it: it.nodeid))}
    kept = [item for item in items if rank[id(item)] % n == i - 1]
    dropped = [item for item in items if rank[id(item)] % n != i - 1]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
    items[:] = kept
