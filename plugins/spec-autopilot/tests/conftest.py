"""環境変数 SPEC_AUTOPILOT_TEST_SHARD=<i>/<n> のとき、収集したテストを並べた順に n 個へ配り、i 番目だけを回す。

CI が job を n 本に分けるために使う。環境変数が無いか空なら全部を回す。
"""
import os
import re
import shutil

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
    kept = [item for idx, item in enumerate(items) if idx % n == i - 1]
    dropped = [item for idx, item in enumerate(items) if idx % n != i - 1]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
    items[:] = kept


@pytest.fixture
def slow_ps(tmp_path_factory, monkeypatch):
    """6 秒待ってから本物の ps を呼ぶ ps を PATH の先頭に置く（ps が遅いマシンの代役。Issue #210）。"""
    real = shutil.which("ps")
    bindir = tmp_path_factory.mktemp("slow_ps")
    script = bindir / "ps"
    script.write_text(f'#!/bin/sh\nsleep 6\nexec {real} "$@"\n', encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
