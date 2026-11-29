"""overnight.got は、記録が無い・None・空・0・空の文字列なら既定値を、値があればその値を返す（`s.get(k) or 既定値` と同じ）。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import overnight  # noqa: E402


@pytest.mark.parametrize("record", [{}, {"k": None}, {"k": []}, {"k": 0}, {"k": ""}])
def test_got_returns_empty_when_key_missing_or_falsy(record):
    assert overnight.got(record, "k", []) == []


def test_got_returns_value_when_present_and_dict_empty_when_missing():
    assert overnight.got({"k": [1]}, "k", []) == [1]
    assert overnight.got({}, "k", {}) == {}
