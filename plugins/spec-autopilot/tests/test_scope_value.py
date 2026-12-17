"""docs/specs/2026-12-18-scope-value-check の R1〜R3。`## 自走の範囲` の `- 範囲:` の値が「PR まで」「マージまで」「マージ・デプロイ・QA まで」のどれとも完全に一致しない
（行が無い・空・説明付き・空白の無い `PRまで`・`**…**`・バッククォート付き・節の外にだけある）spec を、`lint` と新しい合意の `approve`（`--by human`・`--by-advisor`）は ERROR にする。
承認した合意の sha が今の spec と同じ（承認済み）なら、承認し直し・lock・check・merge・qa はこの ERROR で止まらず、今までどおり動く。"""
import os
import time

import pytest

from test_min_fixtures import edit_state, implemented, locked, make_spec, out, repo, reviewed, run, say, state  # noqa: F401（repo は fixture）
from test_min_qa import FILES, SCOPE, qa_repo, qa_text  # noqa: F401（qa_repo は fixture）
from test_deploy_lines import approve_by, not_approved
import ruler

VALUES = ("PR まで", "マージまで", "マージ・デプロイ・QA まで")
GOOD = {"PR まで": "PR まで", "マージまで": "マージまで", "マージ・デプロイ・QA まで": SCOPE, "行末の空白": "マージまで  ", "行末のタブ": "PR まで\t", "2 行で最初が決まった値": "マージまで\n- 範囲: PRまで"}
OUTSIDE = "\n## 補足\n- 範囲: PR まで\n"
BAD = {
    "行が無い": "",
    "空": "- 範囲:\n",
    "説明付き": f"- 範囲: {SCOPE}（デプロイしないと確かめられない）\n",
    "PRまで": "- 範囲: PRまで\n",
    "太字": "- 範囲: **マージまで**\n",
    "バッククォート": "- 範囲: `マージまで`\n",
    "節の外にだけある": "",
    "2 行で最初が説明付き": f"- 範囲: {SCOPE}（説明）\n- 範囲: PR まで\n",
    "行末の全角空白": "- 範囲: マージまで\u3000\n",
}


def scope_text(line, outside=False):
    """範囲の行を line に替えた spec（line が空なら行を書かない）。outside なら、節の外に範囲の行を足す。"""
    base = qa_text(["python3 qa_mark.py m"])
    assert f"- 範囲: {SCOPE}\n" in base
    return base.replace(f"- 範囲: {SCOPE}\n", line) + (OUTSIDE if outside else "")


def bad_text(name):
    return scope_text(BAD[name], outside=name == "節の外にだけある")


def make(repo, text):
    return make_spec(repo, text=text, files=FILES)


def assert_scope_told(r):
    """ERROR で、範囲の行を名指しし、3 つの値を出す（文言の細部には依存しない）。"""
    o = out(r)
    assert r.returncode == 1 and "ERROR" in o and "範囲" in o and all(v in o for v in VALUES) and "別の行" in o and "Traceback" not in o, o


def has_scope_error(r):
    return all(v in out(r) for v in VALUES)


@pytest.mark.parametrize("name", BAD)
def test_r1_lint_refuses_a_scope_line_that_is_not_one_of_the_three_values(repo, name):
    assert_scope_told(run(repo, "lint", str(make(repo, bad_text(name)))))


@pytest.mark.parametrize("value", GOOD.values(), ids=GOOD.keys())
def test_r1_lint_passes_each_of_the_three_values(repo, value):
    r = run(repo, "lint", str(make(repo, scope_text(f"- 範囲: {value}\n"))))
    assert r.returncode == 0 and "ERROR" not in out(r), out(r)


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
@pytest.mark.parametrize("name", BAD)
def test_r2_approve_refuses_a_new_agreement_with_a_scope_line_that_is_not_one_of_the_three_values(repo, name, by):
    d = make(repo, bad_text(name))
    assert_scope_told(approve_by(repo, d, by))
    assert not_approved(d)


@pytest.mark.parametrize("value", GOOD.values(), ids=GOOD.keys())
def test_r2_approve_accepts_each_of_the_three_values(repo, value):
    d = make(repo, scope_text(f"- 範囲: {value}\n"))
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and state(d)["phase"] == "building", out(r)


EXPLAINED = {
    "説明付きの QA まで": f"{SCOPE}（デプロイしないと確かめられない）",
    "説明付きのマージまで": "マージまで（デプロイは無い）",
    "空白の無い PRまで": "PRまで",
}


def approved_with(repo, mark, scope):
    """決まった値で承認・lock した後に、範囲を scope（説明付き）へ書き換え、承認した合意の sha を今の spec に合わせる（前の版で承認した spec を模す）。"""
    d = locked(repo, text=scope_text(f"- 範囲: {SCOPE}\n").replace("qa_mark.py m", f"qa_mark.py {mark}"), files=FILES)
    new = scope_text(f"- 範囲: {scope}\n").replace("qa_mark.py m", f"qa_mark.py {mark}")
    (d / "spec.md").write_text(new, encoding="utf-8")
    sha = ruler.agreement_sha(new)
    edit_state(d, agreement_sha256=sha, human_agreement_sha256=sha)
    return d


@pytest.mark.parametrize("scope", EXPLAINED.values(), ids=EXPLAINED.keys())
def test_r3_an_approved_agreement_with_an_explained_scope_is_reapproved_without_the_scope_error(repo, tmp_path, scope):
    d = approved_with(repo, tmp_path / "mark", scope)
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and not has_scope_error(r) and "ERROR" not in out(r) and state(d)["phase"] == "building", out(r)


def test_r2_an_agreement_changed_after_approval_is_refused_on_approve(repo, tmp_path):
    d = approved_with(repo, tmp_path / "mark", EXPLAINED["説明付きの QA まで"])
    f = d / "spec.md"
    f.write_text(f.read_text(encoding="utf-8").replace("動作 B1", "動作 B1 を変えた"), encoding="utf-8")
    assert_scope_told(approve_by(repo, d, "--by"))


@pytest.mark.parametrize("scope", EXPLAINED.values(), ids=EXPLAINED.keys())
def test_r3_lock_check_merge_and_qa_are_not_stopped_by_the_scope_error(qa_repo, tmp_path, scope):
    d = approved_with(qa_repo, tmp_path / "mark", scope)
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")  # lock の打ち直しに要る
    later = time.time() + 100
    os.utime(d / "advisor.md", (later, later))
    r = run(qa_repo, "lock", str(d))
    assert r.returncode == 0 and "ERROR" not in out(r), out(r)
    implemented(qa_repo, d)
    reviewed(qa_repo, d)
    r = run(qa_repo, "check", str(d))
    assert r.returncode == 0 and not has_scope_error(r) and state(d).get("done_at"), out(r)  # 「PR まで」と同じに done を記録する
    r = run(qa_repo, "merge", str(d))
    assert r.returncode == 1 and "範囲" in out(r) and not has_scope_error(r) and "Traceback" not in out(r), out(r)  # 範囲を理由に断る
    (d / "qa.md").write_text("- B1: 満たす\n", encoding="utf-8")
    os.utime(d / "qa.md", (later, later))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "範囲" in out(r) and not has_scope_error(r) and "Traceback" not in out(r), out(r)  # 範囲を理由に断る


def test_r1_the_error_shows_the_value_it_read_so_an_invisible_character_can_be_seen(repo):
    """行末の全角空白のような見えない文字で外れた値は、読んだ値をエスケープして出す。"""
    r = run(repo, "lint", str(make(repo, bad_text("行末の全角空白"))))
    assert_scope_told(r)
    assert "\\u3000" in out(r), out(r)
