"""docs/specs/2026-12-16-agree-on-goal-only の受入テスト（R1〜R11）。`-k r<N>_` で要件ごとに選べる。

人との合意を目的・期待する動作・QA 方法・許可の範囲に絞り、QA が通るまで複数の PR を続ける。
fixture は test_min_fixtures.py の repo・補助を使うが、spec の本文（新しい形）はこのファイルの goal_spec が作る。
時刻の比較は mtime なので、os.utime で前後をはっきり作る（sleep はしない）。gh は偽物（PATH の先頭）で、CI から本物を呼ばない。
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_min_fixtures import NAME, PLUGIN, SESSION, approve, approved, commit, edit_state, gh_log, git, green, head, implemented, locked, make_spec, out, repo, reviewed, run, runs, say, state

SCOPE_PR = "PR まで"
SCOPE_MERGE = "マージまで"
SCOPE_QA = "マージ・デプロイ・QA まで"
AGREEMENT = ("要点", "目的", "課題", "期待する動作", "QA 方法", "先に決めること", "自走の範囲")
LAUNCH_NONE = "- デプロイの起動: なし（マージした commit で QA）\n"
DEPLOY_AREA = "- デプロイの起動: マージで自動（push の workflow）\n- デプロイの確かめ: deploy\n"
REL = f"docs/specs/{NAME}/spec.md"
FAIL_WITHOUT = "import pathlib, sys\nif not pathlib.Path('{}').exists():\n    print('missing {}')\n    sys.exit(1)\n"
ACCEPT_2 = FAIL_WITHOUT.format("impl2.py", "impl2.py")
ACCEPT_3 = FAIL_WITHOUT.format("impl3.py", "impl3.py")
QA_FILES = {
    "qa_ok.py": "import sys\nwith open(sys.argv[1], 'a') as f:\n    f.write('ran\\n')\nprint('QA-PASS')\n",
    "qa_fail.py": "import sys\nfor i in range(1, 31):\n    print('line', i)\nprint('boom-qa')\nsys.exit(4)\n",
}
DEPLOY_GH = """#!PYTHON
import json, os, sys
d = os.environ["FAKE_GH_DIR"]
args = sys.argv[1:]
open(d + "/log", "a").write(" ".join(args) + "\\n")


def opt(name):
    return args[args.index(name) + 1] if name in args else None


def read(name, default=""):
    try:
        return open(d + "/" + name).read()
    except OSError:
        return default


if args[:2] == ["pr", "checks"]:
    sys.stdout.write(read("checks.txt"))
    sys.exit(int(read("checks.rc", "0")))
if args[:2] == ["pr", "merge"]:
    sys.exit(int(read("merge.rc", "0")))
if args[:2] == ["pr", "view"]:
    jq = opt("--jq")
    if jq is not None and "mergeCommit" in jq:
        print(read("merge_oid").strip())
    sys.exit(0)
if args[:2] == ["run", "list"]:
    rows = json.loads(read("runs.json", "[]"))
    for key, field in (("--commit", "headSha"), ("--workflow", "workflowName")):
        if opt(key) is not None:
            rows = [r for r in rows if r[field] == opt(key)]
    print(json.dumps(rows))
    sys.exit(0)
sys.exit(0)
""".replace("PYTHON", sys.executable)
QA_ALL = "- B1: 満たす\n- B2: 満たす\n"
MERGE_OID = "0123456789abcdef0123456789abcdef01234567"


# ---- 新しい形の spec と、その編集の補助 ----

def goal_spec(scope=SCOPE_MERGE, behaviors=("B1", "B2"), qa_cmds=None, plain_qa=(), area="", decisions="- D1: 保存先は JSON にする\n"):
    """合意の節（要点・目的・課題・期待する動作・QA 方法・先に決めること・自走の範囲）がそろった spec.md。要件は R1・R2。"""
    expected = "".join(f"- {b}: 動作 {b}\n" for b in behaviors)
    method = "".join(f"- {b}: 手順 {b}\n" for b in behaviors)
    rows = "".join(f"- QA {b}: `{c}`\n" for b, c in (qa_cmds or {}).items()) + "".join(f"- QA: `{c}`\n" for c in plain_qa)
    ruler = "- R1: `python3 tests/accept_r1.py`\n- R2: なし（目で見る）\n- 守る: tests/accept_r*.py\n- 逃げ道の許可: なし\n" + rows
    return (
        "# demo\n\n- ADR: docs/adr/demo.md\n\n"
        "## 要点\n- できあがるもの: demo\n- できないこと: なし\n- 例: なし\n\n"
        "## 目的\n足す。\n\n"
        "## 課題\n今は足せない。\n\n"
        f"## 期待する動作\n{expected}\n"
        f"## QA 方法\n{method}\n"
        f"## 先に決めること\n{decisions}\n"
        "## 要件\n- R1: 要件 R1\n- R2: 要件 R2\n\n"
        f"## 物差し\n{ruler}\n"
        f"## 自走の範囲\n- 範囲: {scope}\n{area}"
    )


def drop(text, name):
    return re.sub(rf"^## {re.escape(name)}\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)


def bump(text, name):
    """合意の節 name の中身を変える（1 行足す）。ほかの節は変えない。"""
    return text.replace(f"## {name}\n", f"## {name}\n- 追記: x\n", 1)


NON_AGREEMENT = {
    "requirement-text": lambda t: t.replace("要件 R1", "要件 R1 を言い換えた"),
    "adr-line": lambda t: t.replace("docs/adr/demo.md", "docs/adr/demo-2.md"),
    "impact-section": lambda t: t.replace("## 要件", "## 影響範囲\n- 変える: x\n\n## 要件"),
    "constraint-section": lambda t: t.replace("## 要件", "## 制約\n- 予算: 10 分\n\n## 要件"),
}


def spec_of(d):
    return (d / "spec.md").read_text(encoding="utf-8")


def rewrite(d, fn):
    """spec.md を書き換える（commit しない。spec の置き場の変更は HEAD にも tracked の検査にも入らない）。"""
    (d / "spec.md").write_text(fn(spec_of(d)), encoding="utf-8")


def put_spec(repo, text):
    d = repo / "docs" / "specs" / NAME
    d.mkdir(parents=True)
    (d / "spec.md").write_text(text, encoding="utf-8")
    return d


def set_mtime(path, t):
    os.utime(path, (t, t))


def advisor(d, mtime, verdict="承認: 可"):
    f = d / "advisor.md"
    f.write_text(f"# fable-advisor\n{verdict}\n", encoding="utf-8")
    set_mtime(f, mtime)


def write_qa(d, text, mtime):
    f = d / "qa.md"
    f.write_text(text, encoding="utf-8")
    set_mtime(f, mtime)


def raw_state(d):
    return (d / "state.json").read_bytes()


def ran(mark):
    return mark.read_text(encoding="utf-8").count("ran") if mark.exists() else 0


def merged_goal(repo, **kw):
    """green → merge。範囲は kw（既定は「マージまで」）。spec のディレクトリを返す。"""
    d = green(repo, text=goal_spec(**kw), files=QA_FILES)
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    return d


def merged_qa(repo, tmp_path, qa_cmds=None, **kw):
    """範囲「マージ・デプロイ・QA まで」で、デプロイの待ちが無い spec をマージした後。(spec のディレクトリ, QA の印のファイル)。"""
    mark = tmp_path / "qa-marker"
    cmds = qa_cmds if qa_cmds is not None else {"B1": f"python3 qa_ok.py {mark}"}
    kw.setdefault("area", LAUNCH_NONE)
    return merged_goal(repo, scope=SCOPE_QA, qa_cmds=cmds, **kw), mark


@pytest.fixture
def deploy_repo(repo, tmp_path):
    """gh の偽物を、マージの commit と workflow の実行（runs.json）に応えるものに替える。"""
    gh = tmp_path / "bin" / "gh"
    gh.write_text(DEPLOY_GH, encoding="utf-8")
    gh.chmod(0o755)
    (Path(os.environ["FAKE_GH_DIR"]) / "merge_oid").write_text(MERGE_OID, encoding="utf-8")
    return repo


def set_runs(*rows):
    data = [{"workflowName": w, "status": s, "conclusion": c, "headSha": MERGE_OID, "url": f"https://example.test/runs/{w}"} for w, s, c in rows]
    (Path(os.environ["FAKE_GH_DIR"]) / "runs.json").write_text(json.dumps(data), encoding="utf-8")


def run_lists():
    return [x for x in gh_log() if x.startswith("run list")]


# ---- R1: lint と approve が、欠けた節か番号を名指す ----

@pytest.mark.parametrize("name", AGREEMENT)
def test_r1_lint_names_a_missing_agreement_section(repo, name):
    d = put_spec(repo, drop(goal_spec(), name))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and name in out(r), out(r)


@pytest.mark.parametrize("name", AGREEMENT)
def test_r1_approve_names_a_missing_agreement_section_and_records_nothing(repo, name):
    d = put_spec(repo, drop(goal_spec(), name))
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and name in out(r), out(r)
    assert not (d / "state.json").exists()


BAD_DECISIONS = {"empty": "", "prose-only": "後で決める\n", "none-without-reason": "- なし\n"}


@pytest.mark.parametrize("kind", BAD_DECISIONS)
def test_r1_lint_and_approve_refuse_a_decisions_section_with_no_d_line_or_none_line(repo, kind):
    d = put_spec(repo, goal_spec(decisions=BAD_DECISIONS[kind]))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "先に決めること" in out(r), out(r)
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "先に決めること" in out(r), out(r)


@pytest.mark.parametrize("decisions", ["- D1: 保存先は JSON にする\n", "- D1: a\n- D2: b\n", "- なし（保存先も公開する名前も作らない）\n"])
def test_r1_lint_and_approve_accept_a_d_line_or_a_none_line_with_a_reason(repo, decisions):
    d = put_spec(repo, goal_spec(decisions=decisions))
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_r1_lint_and_approve_name_the_expected_behavior_section_when_it_has_no_b_line(repo):
    text = re.sub(r"(?s)(## 期待する動作\n).*?(?=## QA 方法)", r"\1動作を文で書いただけ\n\n", goal_spec())
    d = put_spec(repo, text)
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "期待する動作" in out(r), out(r)
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and "期待する動作" in out(r), out(r)


@pytest.mark.parametrize("missing", ["B1", "B2"])
def test_r1_lint_and_approve_name_a_b_number_that_the_qa_method_does_not_cover(repo, missing):
    d = put_spec(repo, goal_spec().replace(f"- {missing}: 手順 {missing}\n", ""))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and missing in out(r), out(r)
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 1 and missing in out(r), out(r)
    assert not (d / "state.json").exists()


def test_r1_lint_accepts_three_behaviors_each_with_a_qa_line(repo):
    d = put_spec(repo, goal_spec(behaviors=("B1", "B2", "B3")))
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)


# ---- R2: 承認は合意の節にだけ結ぶ ----

@pytest.mark.parametrize("edit", NON_AGREEMENT)
def test_r2_check_does_not_ask_for_reapproval_when_only_other_sections_changed(repo, edit):
    d = green(repo, text=goal_spec())
    commit(repo, {REL: NON_AGREEMENT[edit](spec_of(d))}, "合意の節以外を直す")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("edit", NON_AGREEMENT)
def test_r2_lock_does_not_ask_for_reapproval_when_only_other_sections_changed(repo, edit):
    d = approved(repo, text=goal_spec())
    rewrite(d, NON_AGREEMENT[edit])
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)


def test_r2_merge_does_not_ask_for_reapproval_when_only_other_sections_changed(repo):
    d = green(repo, text=goal_spec())
    rewrite(d, NON_AGREEMENT["requirement-text"])
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)


def test_r2_qa_does_not_ask_for_reapproval_when_only_other_sections_changed(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    rewrite(d, NON_AGREEMENT["adr-line"])
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("name", AGREEMENT)
def test_r2_check_asks_for_reapproval_when_an_agreement_section_changed(repo, name):
    d = green(repo, text=goal_spec())
    rewrite(d, lambda t: bump(t, name))
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "承認し直" in out(r), out(r)


@pytest.mark.parametrize("name", AGREEMENT)
def test_r2_lock_asks_for_reapproval_when_an_agreement_section_changed(repo, name):
    d = approved(repo, text=goal_spec())
    rewrite(d, lambda t: bump(t, name))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "承認し直" in out(r), out(r)
    assert "ruler" not in state(d)


@pytest.mark.parametrize("name", AGREEMENT)
def test_r2_merge_asks_for_reapproval_when_an_agreement_section_changed(repo, name):
    d = green(repo, text=goal_spec())
    rewrite(d, lambda t: bump(t, name))
    r = run(repo, "merge", str(d))
    assert r.returncode == 1 and "承認し直" in out(r), out(r)
    assert not any(x.startswith("pr merge") for x in gh_log())
    assert state(d)["phase"] == "building"


@pytest.mark.parametrize("name", AGREEMENT)
def test_r2_qa_asks_for_reapproval_when_an_agreement_section_changed(repo, tmp_path, name):
    d, mark = merged_qa(repo, tmp_path)
    rewrite(d, lambda t: bump(t, name))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "承認し直" in out(r), out(r)
    assert state(d)["phase"] == "merged" and ran(mark) == 0
    assert not runs("done")


# ---- R3: 人が承認した spec の合意の節の変更は人だけが承認できる ----

@pytest.mark.parametrize("name", AGREEMENT)
def test_r3_advisor_cannot_approve_a_changed_agreement_of_a_human_approved_spec_but_human_can(repo, name):
    d = approved(repo, text=goal_spec())
    rewrite(d, lambda t: bump(t, name))
    advisor(d, os.path.getmtime(d / "spec.md") + 10)
    before = raw_state(d)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1, out(r)
    assert raw_state(d) == before
    say(d)
    r = run(repo, "approve", str(d), "--by", "human")
    assert r.returncode == 0, out(r)


def test_r3_advisor_approval_is_unchanged_when_the_agreement_is_the_same(repo):
    d = approved(repo, text=goal_spec())
    rewrite(d, NON_AGREEMENT["requirement-text"])
    advisor(d, os.path.getmtime(d / "spec.md") + 10)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("case", ["missing", "older-than-spec", "not-ok"])
def test_r3_advisor_approval_still_needs_a_fresh_ok_when_the_agreement_is_the_same(repo, case):
    d = approved(repo, text=goal_spec())
    rewrite(d, NON_AGREEMENT["requirement-text"])
    spec_t = os.path.getmtime(d / "spec.md")
    if case == "older-than-spec":
        advisor(d, spec_t - 10)
    if case == "not-ok":
        advisor(d, spec_t + 10, verdict="承認: 不可")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1, out(r)


def test_r3_advisor_approves_a_spec_nobody_approved_yet(repo):
    d = make_spec(repo, text=goal_spec())
    advisor(d, os.path.getmtime(d / "spec.md") + 10)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


# ---- R4: lock の打ち直しは fable-advisor の可があるときだけ ----

def relock_setup(repo):
    """lock の後に、次の受入テスト（R2）を commit し、物差しに足した spec。(spec のディレクトリ, 今の時刻)。"""
    d = locked(repo, text=goal_spec())
    now = time.time()
    commit(repo, {"tests/accept_r2.py": ACCEPT_2}, "受入テストを足す")
    commit(repo, {REL: spec_of(d).replace("- R2: なし（目で見る）", "- R2: `python3 tests/accept_r2.py`")}, "物差しを直す")
    return d, now


@pytest.mark.parametrize("case", ["missing", "older-than-lock", "older-than-spec", "not-ok"])
def test_r4_relock_is_refused_and_points_to_fable_advisor_without_a_fresh_ok(repo, case):
    d, now = relock_setup(repo)
    spec_t, advisor_t, verdict = {
        "missing": (now + 10, None, None),
        "older-than-lock": (now - 7200, now - 3600, "承認: 可"),
        "older-than-spec": (now + 200, now + 100, "承認: 可"),
        "not-ok": (now + 100, now + 300, "承認: 不可"),
    }[case]
    set_mtime(d / "spec.md", spec_t)
    if advisor_t is not None:
        advisor(d, advisor_t, verdict)
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "fable-advisor" in out(r), out(r)
    assert raw_state(d) == before


def test_r4_relock_passes_with_a_newer_ok_and_needs_no_human_approval(repo):
    d, now = relock_setup(repo)
    set_mtime(d / "spec.md", now + 100)
    advisor(d, now + 300)
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)
    implemented(repo, d, {"impl.py": "x = 1\n", "impl2.py": "y = 2\n"})
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_r4_the_first_lock_needs_no_advisor(repo):
    d = approved(repo, text=goal_spec())
    assert not (d / "advisor.md").exists()
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)


# ---- R5: 既定のブランチの取り込みだけで守るファイルが変わっても止めない ----

def branch_locked(repo):
    """main に守る対象（tests/accept_r2.py）を足してから work を切り、spec を commit・承認・lock した状態。"""
    commit(repo, {"tests/accept_r2.py": "two\n"}, "main の守る対象")
    git(repo, "checkout", "-q", "-b", "work")
    return locked(repo, text=goal_spec())


def on_main(repo, change):
    git(repo, "checkout", "-q", "main")
    change()
    git(repo, "checkout", "-q", "work")


def finish(repo, d):
    implemented(repo, d)
    reviewed(repo, d)
    return run(repo, "check", str(d))


def merge_main(repo):
    git(repo, "merge", "-q", "--no-ff", "-m", "main を取り込む", "main")


def main_removes(repo):
    git(repo, "rm", "-q", "tests/accept_r2.py")
    git(repo, "commit", "-q", "-m", "main が守る対象を消す")


@pytest.mark.parametrize("kind", ["added", "changed", "removed"])
def test_r5_check_passes_when_only_the_merged_in_default_branch_changed_a_guarded_file(repo, kind):
    d = branch_locked(repo)
    change = {
        "added": lambda: commit(repo, {"tests/accept_r3.py": "three\n"}, "main が守る対象を足す"),
        "changed": lambda: commit(repo, {"tests/accept_r2.py": "two changed on main\n"}, "main が守る対象を変える"),
        "removed": lambda: main_removes(repo),
    }[kind]
    on_main(repo, change)
    merge_main(repo)
    r = finish(repo, d)
    assert r.returncode == 0, out(r)


def test_r5_check_passes_after_rebasing_onto_a_default_branch_that_changed_a_guarded_file(repo):
    d = branch_locked(repo)
    implemented(repo, d)
    on_main(repo, lambda: commit(repo, {"tests/accept_r2.py": "two changed on main\n"}, "main が守る対象を変える"))
    git(repo, "rebase", "-q", "main")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("kind", ["changed", "added", "removed"])
def test_r5_check_still_stops_when_the_spec_own_commit_changed_a_guarded_file(repo, kind):
    d = branch_locked(repo)
    if kind == "changed":
        commit(repo, {"tests/accept_r2.py": "tampered\n"}, "守るファイルを変える")
    elif kind == "added":
        commit(repo, {"tests/accept_r4.py": "four\n"}, "守るファイルを足す")
    else:
        main_removes(repo)
    r = finish(repo, d)
    word = {"changed": "変わった", "added": "増えた", "removed": "消えた"}[kind]
    path = "tests/accept_r4.py" if kind == "added" else "tests/accept_r2.py"
    assert r.returncode == 1 and path in out(r) and word in out(r), out(r)


def test_r5_check_names_only_the_own_change_when_a_merge_also_brought_in_another_guarded_file(repo):
    d = branch_locked(repo)
    on_main(repo, lambda: commit(repo, {"tests/accept_r3.py": "three\n"}, "main が守る対象を足す"))
    merge_main(repo)
    commit(repo, {"tests/accept_r2.py": "tampered\n"}, "守るファイルを変える")
    r = finish(repo, d)
    assert r.returncode == 1 and "tests/accept_r2.py" in out(r), out(r)
    assert "tests/accept_r3.py" not in out(r), out(r)


@pytest.mark.parametrize("kind", ["added", "changed"])
def test_r5_check_still_stops_when_a_merge_conflict_resolution_changed_a_guarded_file(repo, kind):
    d = branch_locked(repo)
    path = "tests/accept_r3.py" if kind == "added" else "tests/accept_r2.py"
    on_main(repo, lambda: commit(repo, {path: "from main\n"}, "main の変更"))
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    (repo / path).write_text("resolved by hand\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "main を取り込む（解決で守るファイルを書き換える）")
    r = finish(repo, d)
    assert r.returncode == 1 and path in out(r), out(r)


def test_r5_check_still_stops_on_an_uncommitted_change_to_a_guarded_file_after_taking_in_the_default_branch(repo):
    d = branch_locked(repo)
    on_main(repo, lambda: commit(repo, {"tests/accept_r2.py": "two changed on main\n"}, "main が守る対象を変える"))
    merge_main(repo)
    implemented(repo, d)
    reviewed(repo, d)
    (repo / "tests" / "accept_r2.py").write_text("dirty\n", encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "tests/accept_r2.py" in out(r), out(r)


def test_r5_check_stops_on_an_uncommitted_new_guarded_file(repo):
    d = branch_locked(repo)
    implemented(repo, d)
    reviewed(repo, d)
    (repo / "tests" / "accept_r5.py").write_text("untracked\n", encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "tests/accept_r5.py" in out(r), out(r)


# ---- R6: high が 2 回出ても blocked にせず、fable-advisor に相談する ----

def implemented_lock(repo):
    d = locked(repo, text=goal_spec())
    implemented(repo, d)
    return d


def two_highs(repo):
    d = implemented_lock(repo)
    for _ in range(2):
        run(repo, "review", str(d), "--high", "1")
    return d


def test_r6_the_first_high_keeps_the_phase_building(repo):
    d = implemented_lock(repo)
    r = run(repo, "review", str(d), "--high", "1")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_r6_the_second_high_points_to_fable_advisor_and_does_not_block(repo):
    d = implemented_lock(repo)
    run(repo, "review", str(d), "--high", "1")
    r = run(repo, "review", str(d), "--high", "2")
    assert r.returncode == 0 and "fable-advisor" in out(r), out(r)
    assert state(d)["phase"] == "building"
    assert not runs("block")


def test_r6_a_third_high_still_does_not_block(repo):
    d = two_highs(repo)
    r = run(repo, "review", str(d), "--high", "1")
    assert r.returncode == 0 and "fable-advisor" in out(r), out(r)
    assert state(d)["phase"] == "building"


def after_two_highs(repo):
    """2 回 high の後、直して high 0 の評価を記録した状態。"""
    d = two_highs(repo)
    commit(repo, {"fix.py": "z = 3\n"}, "直す")
    reviewed(repo, d)
    return d


def test_r6_check_stops_after_two_highs_when_there_is_no_advisor_ok(repo):
    d = after_two_highs(repo)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "advisor" in out(r), out(r)
    assert "green" not in state(d)


@pytest.mark.parametrize("case", ["older-than-the-last-high", "not-ok"])
def test_r6_check_stops_after_two_highs_when_the_advisor_ok_is_old_or_not_ok(repo, case):
    d = after_two_highs(repo)
    if case == "older-than-the-last-high":
        advisor(d, time.time() - 3600)
    else:
        advisor(d, time.time() + 1000, verdict="承認: 不可")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "advisor" in out(r), out(r)


def test_r6_check_passes_after_two_highs_with_an_advisor_ok_newer_than_the_last_high(repo):
    d = after_two_highs(repo)
    advisor(d, time.time() + 1000)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_r6_check_needs_no_advisor_after_a_single_high(repo):
    d = implemented_lock(repo)
    run(repo, "review", str(d), "--high", "1")
    commit(repo, {"fix.py": "z = 3\n"}, "直す")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


# ---- R7: 「マージまで」は merge が merged にし、done は QA が記録する ----

def test_r7_merge_scope_check_and_merge_do_not_record_done_and_merge_sets_merged(repo):
    d = green(repo, text=goal_spec(scope=SCOPE_MERGE))
    assert not runs("done")
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "merged" and "merged" in state(d)
    assert len(runs("merged")) == 1
    assert not runs("done")


def test_r7_qa_scope_merge_sets_merged_and_records_no_done(repo):
    d = green(repo, text=goal_spec(scope=SCOPE_QA, area=LAUNCH_NONE))
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "merged"
    assert not runs("done")


def test_r7_pr_scope_check_records_done_and_merge_is_refused(repo):
    d = green(repo, text=goal_spec(scope=SCOPE_PR))
    assert len(runs("done")) == 1
    r = run(repo, "merge", str(d))
    assert r.returncode == 1, out(r)
    assert not any(x.startswith("pr merge") for x in gh_log())


# ---- R8: merged の spec への lock が次の PR を始める ----

NEXT_REQ = ("- R2: 要件 R2\n", "- R2: 要件 R2\n- R3: 要件 R3\n")
NEXT_RULER = ("- R2: なし（目で見る）\n", "- R2: なし（目で見る）\n- R3: `python3 tests/accept_r3.py`\n")


def merged_with_records(repo):
    d = green(repo, text=goal_spec())
    edit_state(d, phase="merged", merged={"sha": head(repo), "at": 1.0}, wait={"kind": "deploy", "sha": head(repo), "at": 1.0})
    return d


def write_next_pr(repo, d, accept=ACCEPT_3):
    """次の PR の要件と受入テストを書いて commit する（要件に R3 を足し、物差しにそのコマンドを足す）。"""
    text = spec_of(d).replace(*NEXT_REQ).replace(*NEXT_RULER)
    commit(repo, {"tests/accept_r3.py": accept, REL: text}, "次の PR の要件と受入テスト")


def test_r8_lock_on_a_merged_spec_starts_the_next_pr_without_an_advisor_ok(repo):
    d = merged_with_records(repo)
    before = state(d)
    assert before["reviews"] and before["green"]
    write_next_pr(repo, d)
    assert not (d / "advisor.md").exists()
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)
    after = state(d)
    assert after["phase"] == "building"
    assert not after.get("reviews") and not after.get("green") and not after.get("wait")
    for key, value in before.items():
        if key.startswith("approved") or "sha" in key or key == "merged":
            assert after[key] == value, key
    implemented(repo, d, {"impl3.py": "w = 3\n"})
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_r8_lock_error_on_a_merged_spec_changes_nothing(repo):
    d = merged_with_records(repo)
    write_next_pr(repo, d, accept="print('already passes')\n")
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1, out(r)
    assert raw_state(d) == before
    assert state(d)["phase"] == "merged"


def test_r8_lock_on_a_merged_spec_asks_for_reapproval_when_the_agreement_changed_and_changes_nothing(repo):
    d = merged_with_records(repo)
    write_next_pr(repo, d)
    rewrite(d, lambda t: bump(t, "目的"))
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "承認し直" in out(r), out(r)
    assert raw_state(d) == before


# ---- R9: qa は期待する動作ごとに判定し、全部満たしたときだけ done ----

def qa_cmds(mark, **extra):
    return {"B1": f"python3 qa_ok.py {mark}", **extra}


def test_r9_qa_records_done_when_the_command_and_qa_md_cover_every_behavior(repo, tmp_path):
    d, mark = merged_qa(repo, tmp_path)
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(mark) == 1
    assert state(d)["phase"] == "done" and len(runs("done")) == 1


def test_r9_qa_does_not_record_done_when_every_command_passes_but_there_is_no_qa_md(repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d, _ = merged_qa(repo, tmp_path, qa_cmds=qa_cmds(mark, B2=f"python3 qa_ok.py {mark}"))
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "B2" in out(r) and "次の PR" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_records_done_from_qa_md_alone_when_no_behavior_has_a_command(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path, qa_cmds={})
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "done" and len(runs("done")) == 1


def test_r9_qa_names_a_behavior_whose_command_passes_but_qa_md_has_no_line_for_it(repo, tmp_path):
    d, mark = merged_qa(repo, tmp_path)
    write_qa(d, "- B2: 満たす\n", time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "次の PR" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_names_a_behavior_whose_command_passes_but_qa_md_says_not_satisfied(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    write_qa(d, "- B1: 満たさない（保存されない）\n- B2: 満たす\n", time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_names_a_behavior_whose_command_passes_but_qa_md_is_older_than_the_merge(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    write_qa(d, QA_ALL, time.time() - 3600)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "B2" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_names_every_behavior_and_points_to_the_next_pr_when_there_is_no_qa_md(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "B2" in out(r) and "次の PR" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_names_every_remaining_number(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path, behaviors=("B1", "B2", "B3"))
    r = run(repo, "qa", str(d))
    assert r.returncode == 1, out(r)
    assert "B1" in out(r) and "B2" in out(r) and "B3" in out(r) and "次の PR" in out(r), out(r)
    assert state(d)["phase"] == "merged"


def test_r9_qa_names_the_one_behavior_left_when_the_others_are_in_qa_md(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path, behaviors=("B1", "B2", "B3"))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B3" in out(r) and "次の PR" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_does_not_count_a_line_that_says_the_behavior_is_not_satisfied(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    write_qa(d, "- B1: 満たす\n- B2: 満たさない（保存されない）\n", time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B2" in out(r), out(r)
    assert state(d)["phase"] == "merged"


def test_r9_qa_does_not_record_done_when_qa_md_says_satisfied_but_the_command_fails(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path, qa_cmds={"B1": "python3 qa_fail.py"})
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "qa_fail.py" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_still_runs_a_numberless_qa_command_and_a_failure_blocks_done(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path, plain_qa=("python3 qa_fail.py",))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "qa_fail.py" in out(r) and "boom-qa" in out(r), out(r)
    assert state(d)["phase"] == "merged" and not runs("done")


def test_r9_qa_runs_a_numberless_qa_command_together_with_the_behavior_checks(repo, tmp_path):
    plain = tmp_path / "plain-marker"
    d, mark = merged_qa(repo, tmp_path, plain_qa=(f"python3 qa_ok.py {plain}",))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(plain) == 1 and ran(mark) == 1
    assert state(d)["phase"] == "done"


# ---- R10: 「マージまで」にも qa が打て、デプロイの待ちを見ない ----

def test_r10_qa_runs_for_a_merge_scope_spec_and_never_looks_at_the_deploy(deploy_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = merged_goal(deploy_repo, scope=SCOPE_MERGE, qa_cmds=qa_cmds(mark), area=DEPLOY_AREA)
    set_runs(("deploy", "in_progress", ""))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(deploy_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "done" and ran(mark) == 1
    assert not run_lists()


def test_r10_qa_for_a_merge_scope_spec_names_the_missing_behavior(repo, tmp_path):
    d = merged_goal(repo, scope=SCOPE_MERGE, qa_cmds=qa_cmds(tmp_path / "m"))
    r = run(repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "B2" in out(r), out(r)
    assert state(d)["phase"] == "merged"


def test_r10_qa_scope_still_waits_for_a_deploy_that_is_not_finished(deploy_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = merged_goal(deploy_repo, scope=SCOPE_QA, qa_cmds=qa_cmds(mark), area=DEPLOY_AREA)
    set_runs(("deploy", "in_progress", ""))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(deploy_repo, "qa", str(d))
    assert r.returncode == 3 and "デプロイを待つ" in out(r), out(r)
    assert ran(mark) == 0 and state(d)["phase"] == "merged"
    assert run_lists()


def test_r10_qa_scope_still_reports_a_failed_deploy_with_its_url(deploy_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = merged_goal(deploy_repo, scope=SCOPE_QA, qa_cmds=qa_cmds(mark), area=DEPLOY_AREA)
    set_runs(("deploy", "completed", "failure"))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(deploy_repo, "qa", str(d))
    assert r.returncode == 1 and "https://example.test/runs/deploy" in out(r), out(r)
    assert ran(mark) == 0 and state(d)["phase"] == "merged"


def test_r10_qa_scope_records_done_after_the_deploy_succeeded(deploy_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = merged_goal(deploy_repo, scope=SCOPE_QA, qa_cmds=qa_cmds(mark), area=DEPLOY_AREA)
    set_runs(("deploy", "completed", "success"))
    write_qa(d, QA_ALL, time.time() + 100)
    r = run(deploy_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "done" and ran(mark) == 1


# ---- R11: Stop hook と SessionStart は merged の spec に qa か次の PR の lock を案内する ----

def stop_entry(root):
    payload = json.dumps({"session_id": SESSION, "cwd": str(root), "stop_hook_active": False})
    r = subprocess.run(["sh", str(PLUGIN / "hooks" / "stop.sh")], input=payload, cwd=root, capture_output=True, text=True, env=dict(os.environ))
    return r, (json.loads(r.stdout) if r.stdout.strip() else None)


def session_entry(root):
    r = subprocess.run([sys.executable, str(PLUGIN / "hooks" / "session_start.py")], input=json.dumps({"cwd": str(root)}), cwd=root,
                       capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


def merged_only(repo):
    d = approved(repo, text=goal_spec())
    edit_state(d, phase="merged", merged={"sha": head(repo), "at": 1.0})
    return d


def test_r11_stop_hook_tells_a_merged_spec_to_run_qa_or_to_lock_the_next_pr(repo):
    d = merged_only(repo)
    r, answer = stop_entry(repo)
    assert r.returncode == 0
    reason = answer["decision"] == "block" and answer["reason"]
    assert "autopilot.py qa" in reason and "autopilot.py lock" in reason and "次の PR" in reason and str(d) in reason, reason


def test_r11_session_start_tells_a_merged_spec_to_run_qa_or_to_lock_the_next_pr(repo):
    d = merged_only(repo)
    text = session_entry(repo)
    assert d.name in text and "autopilot.py qa" in text and "autopilot.py lock" in text and "次の PR" in text, text
    assert len(text) <= 800


def test_r11_stop_hook_still_names_check_for_a_building_spec(repo):
    d = approved(repo, text=goal_spec())
    r, answer = stop_entry(repo)
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]
