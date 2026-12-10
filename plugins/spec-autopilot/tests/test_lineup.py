"""複数の spec をまとめて承認し（approve --queue）、夜の間に 1 本ずつ着手する（lineup.py next）流れを、
入口（autopilot.py・lineup.py の CLI、Stop hook、SessionStart hook）から通して確かめる。"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import pytest

from test_autopilot import (EXISTING_SECTIONS, GOOD_SPEC, PLUGIN, existing_repo, existing_spec, init_spec, make_done, repo, run, state,  # noqa: F401
                           stop_hook, user_says, write_files)
from test_size import six_changed_files
from test_overnight import FULL, GIT, gh, scoped  # noqa: F401
from test_rollback import NIGHT_NOTES, aws_home, fake_mac, gdd_on, night_mac, with_budget

LINEUP = PLUGIN / "scripts" / "lineup.py"
START = PLUGIN / "hooks" / "session_start.py"
GIT_IDENTITY = {f"GIT_{k}_{f}": v for k in ("AUTHOR", "COMMITTER") for f, v in (("NAME", "t"), ("EMAIL", "t@example.com"))}


def line_subprocess(repo, *args, session="s1"):
    """入口（__main__・引数・環境変数・終了コード・標準出力と標準エラー）を確かめるテストだけが使う。"""
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": session, **GIT_IDENTITY}  # CI の runner には git の identity が無い（載せ替えの commit・rebase が要る）
    return subprocess.run([sys.executable, str(LINEUP), *args], cwd=repo, capture_output=True, text=True, env=env,
                          timeout=60)


def line(repo, *args, session="s1"):
    """line_subprocess と同じ入力・同じ欄（returncode・stdout・stderr）で、lineup.main を同じプロセスで呼ぶ（時間が減る）。
    cwd と環境変数は呼ぶ間だけ差し替えて戻す。SystemExit は subprocess と同じ終了コードにする（None は 0、文字列は 1 で標準エラーに出す）。
    握りつぶさない例外は終了コード 1 と traceback にする。subprocess の timeout=60 は同じプロセスでは効かない（止まらない呼び出しは pytest ごと止まる。
    lineup.py の git は自前の timeout=120 を持つので、止まる経路は main の中に無い）。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    patch = {"CLAUDE_CODE_SESSION_ID": session, **GIT_IDENTITY}
    saved_env, saved_cwd, out, err = {k: os.environ.get(k) for k in patch}, os.getcwd(), io.StringIO(), io.StringIO()
    os.environ.update(patch)
    os.chdir(repo)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = lineup.main(list(args))
            except SystemExit as e:
                code = e.code
            except Exception:
                traceback.print_exc()
                code = 1
        if code is not None and not isinstance(code, int):
            err.write(f"{code}\n")
            code = 1
    finally:
        os.chdir(saved_cwd)
        for k, v in saved_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return subprocess.CompletedProcess([sys.executable, str(LINEUP), *args], code or 0, out.getvalue(), err.getvalue())


def spec(repo, slug, after=None, size="S", text=GOOD_SPEC):
    d = init_spec(repo, slug)
    rows = f"- 大きさ: {size}" + (f"\n- 依る spec: {after.name}" if after else "")
    (d / "spec.md").write_text(text.replace("- 大きさ: S", rows), encoding="utf-8")
    return d


def queue(repo, *dirs):
    user_says(repo)
    for d in dirs:
        r = run(repo, "approve", str(d), "--by", "OK", "--queue")
        assert r.returncode == 0, r.stdout + r.stderr


def record(session="s1"):
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{session}.json"
    return json.loads(f.read_text(encoding="utf-8"))


def set_phase(d, **kv):
    s = state(d)
    s.update(kv)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


def runs():
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def waits_with(d, *words):
    """d が queued のまま、state.json の waiting_on に理由の文と時刻があり、理由が words を全部含む。理由を返す。"""
    s = state(d)
    w = s.get("waiting_on") or {}
    assert s["phase"] == "queued" and not s.get("blocked"), s
    assert isinstance(w.get("reason"), str) and isinstance(w.get("at"), float), w
    assert all(x in w["reason"] for x in words), w["reason"]
    return w["reason"]


def block_it(d):
    set_phase(d, phase="blocked", blocked={"req": "R1", "reason": "x", "evidence": "y", "at": time.time()})


SLACK = GOOD_SPEC.replace("- AWS の profile: なし", "- 通知: Slack の DM\n- AWS の profile: なし")


# --- まとめて承認する ---

def test_one_utterance_queues_several_specs_without_starting_the_clock(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    for d in (a, b):
        s = state(d)
        assert s["phase"] == "queued" and "approved_at" not in s and s["spec_sha256"] and s["approved_by"] == "OK"
    assert record() == [str(a.resolve()), str(b.resolve())]


def test_queue_still_needs_an_utterance_after_the_last_change_of_the_spec(repo):
    a = spec(repo, "a")
    user_says(repo)
    time.sleep(0.01)
    (a / "spec.md").write_text((a / "spec.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    r = run(repo, "approve", str(a), "--by", "OK", "--queue")
    assert r.returncode == 1 and state(a)["phase"] == "discovery"


def test_queue_refuses_a_dependency_that_this_session_has_not_approved(repo):
    other = spec(repo, "other")
    b = spec(repo, "b", after=other, size="M")
    user_says(repo)
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and other.name in r.stdout + r.stderr and state(b)["phase"] == "discovery"


def test_queue_refuses_a_small_spec_that_depends_on_another(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="S")
    user_says(repo)
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and "M 以上" in r.stdout and state(b)["phase"] == "discovery"


DEPENDENT_SMALL = "依る spec のある spec は、承認の時点で S の試作を作れない。大きさを M 以上にする"


def test_lint_queue_errors_for_a_small_spec_that_depends_on_another(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="S")
    r = run(repo, "lint", str(b), "--queue")
    assert r.returncode == 1 and DEPENDENT_SMALL in r.stdout + r.stderr


def test_lint_queue_does_not_give_the_dependent_small_error_for_a_medium_spec(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    r = run(repo, "lint", str(b), "--queue")
    assert DEPENDENT_SMALL not in r.stdout + r.stderr


def test_approve_queue_gives_the_dependent_small_error_once(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="S")
    user_says(repo)
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and (r.stdout + r.stderr).count(DEPENDENT_SMALL) == 1


def test_queue_measures_the_sso_session_with_the_budgets_queued_before(repo, tmp_path, monkeypatch):
    aws_home(tmp_path, monkeypatch, 100)  # 1 本は 30 分 + マージ後 30 分で入るが、2 本目は 120 分で入らない
    text = scoped(FULL, **{"AWS の profile": "dev"})
    a, b = spec(repo, "a", text=text), spec(repo, "b", text=text)
    user_says(repo)
    assert run(repo, "approve", str(a), "--by", "OK", "--queue").returncode == 0
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and "aws sso login" in r.stdout and state(b)["phase"] == "discovery"


def night_notes_of_the_second(repo, tmp_path, monkeypatch, first, second):
    """1 本目を first 分（マージ後の予算なし → 見込みは 2 倍）、2 本目を second 分でまとめて承認し、2 本目の承認の出力を返す。"""
    fake_mac(tmp_path, monkeypatch, batt="Now drawing from 'Battery Power'", autoinstall="1", awake="0")
    monkeypatch.setenv("HOME", str(tmp_path / "nohome"))
    a = spec(repo, "a", text=with_budget(scoped(FULL), first))
    b = spec(repo, "b", text=with_budget(scoped(FULL), second))
    user_says(repo)
    assert run(repo, "approve", str(a), "--by", "OK", "--queue").returncode == 0
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_queue_gives_no_night_notes_when_the_specs_queued_before_and_this_one_total_an_hour(repo, tmp_path, monkeypatch):
    out = night_notes_of_the_second(repo, tmp_path, monkeypatch, 10, 20)  # 前に 10＋10 分、この spec は 20＋20 分
    assert not [w for w in NIGHT_NOTES if w in out], out


def test_queue_gives_the_night_notes_when_the_specs_queued_before_push_the_end_past_an_hour(repo, tmp_path, monkeypatch):
    out = night_notes_of_the_second(repo, tmp_path, monkeypatch, 20, 20)  # 前に 20＋20 分、この spec は 20＋20 分で 80 分
    assert all(w in out for w in NIGHT_NOTES), out


def third_of_three_30_minute_specs(repo, tmp_path, monkeypatch):
    """予算 30 分（見込み 60 分）の spec 3 本のうち、1・2 本目を approve --queue で queued にして 3 本目を返す。"""
    night_mac(tmp_path, monkeypatch)
    a, b, c = (spec(repo, x, text=with_budget(scoped(FULL), 30)) for x in "abc")
    queue(repo, a, b)
    return c


def test_lint_queue_gives_the_night_notes_when_the_specs_ahead_push_the_end_past_an_hour(repo, tmp_path, monkeypatch):
    c = third_of_three_30_minute_specs(repo, tmp_path, monkeypatch)
    r = run(repo, "lint", str(c), "--queue")
    assert r.returncode == 0, r.stdout + r.stderr
    assert all(w in r.stdout for w in NIGHT_NOTES), r.stdout


def test_lint_without_queue_gives_no_night_notes_for_the_same_third_spec(repo, tmp_path, monkeypatch):
    c = third_of_three_30_minute_specs(repo, tmp_path, monkeypatch)
    r = run(repo, "lint", str(c))
    assert r.returncode == 0, r.stdout + r.stderr
    assert not [w for w in NIGHT_NOTES if w in r.stdout], r.stdout


# --- 着手（next） ---

def test_next_starts_the_first_queued_spec_without_an_utterance(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    before = time.time()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(a)["approved_at"] >= before and state(a)["budget_min"] == 30
    assert state(b)["phase"] == "queued"
    assert run(repo, "status", str(a)).stdout.count("予算") == 1


def test_next_refuses_while_a_spec_is_building(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0
    r = line(repo, "next")
    assert r.returncode == 1 and a.name in r.stdout + r.stderr and state(b)["phase"] == "queued"


# 入口（__main__・引数・CLAUDE_CODE_SESSION_ID・終了コード・標準出力と標準エラー）は subprocess のまま確かめる。
# ほかのテストの line は同じプロセスで main を呼ぶ。次の parity のテストが、両方が同じ結果を返すことを確かめる

def test_entry_next_starts_the_first_queued_spec_as_a_command(repo):
    a = spec(repo, "a")
    queue(repo, a)
    r = line_subprocess(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building"


def test_entry_next_reads_the_session_from_CLAUDE_CODE_SESSION_ID(repo):
    a = spec(repo, "a")
    queue(repo, a)  # s1 で承認した
    r = line_subprocess(repo, "next", session="s2")
    assert r.returncode == 0 and "着手できる spec は無い" in r.stdout and state(a)["phase"] == "queued"
    assert line_subprocess(repo, "next", session="s1").returncode == 0 and state(a)["phase"] == "building"


def test_entry_next_exits_with_1_while_a_spec_is_building_as_a_command(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line_subprocess(repo, "next").returncode == 0
    r = line_subprocess(repo, "next")
    assert r.returncode == 1 and a.name in r.stdout and state(b)["phase"] == "queued"


def test_entry_hold_sets_a_review_wait_aside_as_a_command(repo, gh):
    a = spec(repo, "a")
    queue(repo, a)
    assert line_subprocess(repo, "next").returncode == 0
    gh.answers("pr view", [{"out": {"reviewDecision": "REVIEW_REQUIRED", "headRefOid": "h1"}}])
    r = line_subprocess(repo, "hold", str(a), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "hold: PR 7" in r.stdout and state(a)["phase"] == "wait" and state(a)["wait"]["pr"] == 7


def test_entry_hold_without_pr_exits_with_2_and_names_the_option_on_stderr(repo):
    r = line_subprocess(repo, "hold", str(repo / "docs" / "specs" / "x"))
    assert r.returncode == 2 and "--pr" in r.stderr and r.stdout == ""


@pytest.mark.parametrize("args", [("next",), ("hold", "{missing}", "--pr", "7"), ("hold", "{queued}", "--pr", "7"), ("bogus",), ()],
                         ids=["next-with-nothing-queued", "hold-of-a-missing-spec", "hold-of-a-queued-spec", "unknown-subcommand", "no-subcommand"])
def test_line_in_process_returns_the_same_code_and_output_as_the_command(repo, args):
    q = spec(repo, "q")
    if "{queued}" in args:
        queue(repo, q)
    fill = {"{missing}": str(repo / "docs" / "specs" / "nope"), "{queued}": str(q)}
    args = tuple(fill.get(x, x) for x in args)

    inproc, command = line(repo, *args), line_subprocess(repo, *args)

    last = (lambda e: e.strip().splitlines()[-1]) if "Traceback" in command.stderr else (lambda e: e)  # traceback の frame は入口の分だけ違う。例外の行を比べる
    assert (inproc.returncode, inproc.stdout, last(inproc.stderr)) == (command.returncode, command.stdout, last(command.stderr))
    assert command.returncode != 0 or args == ("next",)


def test_line_in_process_leaves_cwd_and_environment_as_they_were(repo, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "outer")
    monkeypatch.delenv("GIT_AUTHOR_NAME", raising=False)
    before = (os.getcwd(), dict(os.environ))

    line(repo, "next", session="s9")
    line(repo, "bogus")  # SystemExit で抜けても戻る

    assert (os.getcwd(), dict(os.environ)) == before


def test_next_blocks_a_spec_changed_after_the_approval_and_starts_the_following_one(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "spec.md").write_text((a / "spec.md").read_text(encoding="utf-8").replace("Enter", "Space"), encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "blocked" and "変わった" in state(a)["blocked"]["reason"]
    assert state(b)["phase"] == "building"
    assert str(a.resolve()) not in record()


def test_approve_after_the_start_block_queues_the_spec_while_another_is_building(repo):
    """着手の block の後に --queue なしで承認し直しても、next が先に着手した spec と 2 本同時に building にしない（Issue #382）。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "spec.md").write_text((a / "spec.md").read_text(encoding="utf-8").replace("Enter", "Space"), encoding="utf-8")
    assert line(repo, "next").returncode == 0
    assert state(a)["phase"] == "blocked" and state(b)["phase"] == "building"
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "queued" and state(b)["phase"] == "building"
    assert "queued:" in r.stdout and str(b.resolve()) in r.stdout, r.stdout


def test_approve_after_the_start_block_starts_the_spec_when_no_other_spec_is_building(repo):
    """ほかの spec が queued のままなら（自走中でなければ）、block の後の承認し直しは今までどおり自走に入る。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    block_it(a)
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(b)["phase"] == "queued"


def test_next_starts_a_large_spec_approved_again_with_queue_after_a_block(repo):
    """block の後に approve --queue で承認し直した申告 L の spec は、着手の lint で初回の合意として止まらず building になる（Issue #423）。"""
    d = existing_spec(repo, size="- 大きさ: L")
    six_changed_files(repo)
    block_it(d)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK", "--queue")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "queued" and state(d)["queued_from"] == "blocked"
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building", state(d)["blocked"]


def test_next_starts_a_large_spec_queued_from_discovery_and_says_to_split_the_pr_in_a_note(repo):
    """壁打ちから approve --queue で入れた spec が着手の時点で L になっていても、block にせず、stacked PR に分ける NOTE を出して着手する。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import building
    d = existing_spec(repo, size="- 大きさ: M")
    queue(repo, d)
    assert state(d)["queued_from"] == "discovery"
    f = d / "spec.md"
    f.write_text(f.read_text(encoding="utf-8").replace("- 大きさ: M", "- 大きさ: L"), encoding="utf-8")
    assert state(d)["spec_sha256"] == building.sha(d)  # 大きさの行だけの書き換えでは承認のハッシュが変わらない（承認し直しを求めない）
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building", state(d).get("blocked")
    assert "NOTE: 大きさが L になった。PR は 1 本にせず" in r.stdout and "申告 L" in r.stdout, r.stdout


def test_next_starts_a_small_declared_spec_counted_large_with_a_note(repo):
    """申告 S の spec が、queue に入れた後に数えた大きさ M 以上になっていても（着手は phase が queued）、block にせず着手する。"""
    d = existing_spec(repo, size="- 大きさ: S")
    (repo / "src" / "board.js").write_text("// 試作\n", encoding="utf-8")  # S は承認の前に試作の差分が要る
    queue(repo, d)
    six_changed_files(repo)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building", state(d).get("blocked")
    assert "NOTE: 大きさが L になった。PR は 1 本にせず" in r.stdout and "申告 S・数えた大きさ L" in r.stdout, r.stdout


def test_next_starts_a_small_declared_spec_counted_medium_and_tells_the_counted_size_in_a_note(repo):
    """申告 S・数えた大きさ M の spec の着手は、block にせず、数えた大きさを NOTE に出す（R3）。"""
    d = existing_spec(repo, size="- 大きさ: S")
    (repo / "src" / "board.js").write_text("// 試作\n", encoding="utf-8")
    queue(repo, d)
    write_files(repo, {"src/board.js": "x\n", "src/game.js": "y\n"})
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building", state(d).get("blocked")
    assert "NOTE: 大きさ S は数えた大きさ M" in r.stdout and "数えた大きさで進める" in r.stdout, r.stdout


def test_next_starts_a_medium_declared_spec_counted_large_with_a_note_naming_the_counted_size(repo):
    """申告 M・数えた大きさ L の spec の着手は、block にせず、数えた大きさ L を含む NOTE を出して building にする（R3）。"""
    d = existing_spec(repo, size="- 大きさ: M")
    write_files(repo, {"src/board.js": "x\n", "src/game.js": "y\n"})
    queue(repo, d)
    six_changed_files(repo)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building", state(d).get("blocked")
    assert "数えた大きさ L" in r.stdout and "申告 M" in r.stdout, r.stdout


def test_approve_again_after_a_block_with_a_medium_declared_spec_counted_large_passes_with_a_note(repo):
    """block の後の承認し直しは、申告 M・数えた大きさ L でも ERROR にせず、数えた大きさの NOTE を出して building にする（R3）。"""
    d = existing_spec(repo, size="- 大きさ: M")
    write_files(repo, {"src/board.js": "x\n", "src/game.js": "y\n"})
    block_it(d)
    six_changed_files(repo)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building"
    assert "数えた大きさ L" in r.stdout, r.stdout


def test_lint_of_a_dependent_large_spec_gives_the_split_pr_note_without_an_error(repo):
    """依る spec のある既存の repo の申告 L の spec は、lint が ERROR を出さず、stacked PR に分ける NOTE を出す（R1）。"""
    _, b = dependent(repo, size="- 大きさ: L")
    r = run(repo, "lint", str(b))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "NOTE: 大きさが L になった。PR は 1 本にせず" in r.stdout and "申告 L" in r.stdout, r.stdout


def test_approve_in_discovery_still_starts_the_spec_while_another_is_building(repo):
    """行列に入れるのは block の後の承認し直しだけ。壁打ち中の spec を人が承認すれば、ほかが自走中でも今までどおり自走に入る。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, b)
    assert line(repo, "next").returncode == 0 and state(b)["phase"] == "building"
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(b)["phase"] == "building"


def outside_block_while_next_starts_the_other(repo, wait=False):
    """a を着手して外の原因で block し（wait から block する形も）、その間に next が b に着手した形にする。a・b を返す。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0 and state(a)["phase"] == "building"
    if wait:
        assert run(repo, "wait", str(a), "--reason", "確認").returncode == 0
    time.sleep(0.02)
    r = run(repo, "block", str(a), "--req", "R1", "--reason", "差分の外のテストが赤い", "--evidence", "ci", "--outside")
    assert r.returncode == 0, r.stdout + r.stderr
    assert line(repo, "next").returncode == 0 and state(b)["phase"] == "building"
    return a, b


def test_resume_of_an_outside_block_is_refused_while_another_spec_is_building(repo):
    """外の原因の block の間に next が b に着手したら、resume は a を building に戻さず、b を名指しして断る（Issue #384）。"""
    a, b = outside_block_while_next_starts_the_other(repo)
    r = run(repo, "resume", str(a))
    assert r.returncode != 0
    assert state(a)["phase"] == "blocked" and state(b)["phase"] == "building"
    assert str(b) in r.stdout + r.stderr, r.stdout + r.stderr


def test_resume_of_an_outside_block_returns_to_building_when_no_other_spec_is_building(repo):
    """ほかの spec が building でない（b は queued のまま）なら、外の原因の block の resume は今までどおり building に戻す。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0
    time.sleep(0.02)
    assert run(repo, "block", str(a), "--req", "R1", "--reason", "差分の外のテストが赤い", "--evidence", "ci", "--outside").returncode == 0
    r = run(repo, "resume", str(a))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(b)["phase"] == "queued"


def test_resume_of_an_outside_block_from_wait_returns_to_wait_even_while_another_spec_is_building(repo):
    """block の前が wait なら、resume は building にならず wait に戻るだけなので、ほかの spec が自走中でも断らない。"""
    a, b = outside_block_while_next_starts_the_other(repo, wait=True)
    r = run(repo, "resume", str(a))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "wait" and state(b)["phase"] == "building"


@pytest.mark.parametrize("content", [b"{broken", b"[]"])
def test_approve_after_the_start_block_does_not_count_a_spec_whose_state_json_cannot_be_read(repo, content):
    """記録にある別の spec の state.json が読めなくても、承認し直しは止めず、その spec を自走中に数えない。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    block_it(a)
    (b / "state.json").write_bytes(content)
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building"


def test_next_blocks_a_spec_whose_check_at_the_start_fails(repo):
    a = spec(repo, "a")
    queue(repo, a)
    gdd_on(repo)
    (repo / ".claude").mkdir()
    (repo / ".claude" / "gdd-dev.local.md").write_text("---\nactive: true\n---\n", encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "blocked" and "GDD" in state(a)["blocked"]["reason"]


def test_next_keeps_the_spec_that_depends_on_a_blocked_spec_queued_and_writes_no_block_row(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    before = runs()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    reason = waits_with(b, a.name, "block")
    assert f"waiting: {b.name}（{reason}）" in r.stdout, r.stdout  # 待つ spec ごとに 1 行を出す
    assert runs() == before
    assert str(repo) not in reason and str(Path.home()) not in reason


def test_next_does_not_rewrite_the_waiting_reason_nor_notify_again_while_the_reason_stays(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M", text=SLACK)
    queue(repo, b)
    block_it(a)
    first = line(repo, "next")
    waits_with(b, a.name)
    written = state(b)["waiting_on"]
    assert first.stdout.count("NOTE: Slack の MCP") == 1, first.stdout  # 理由を初めて書いたとき、block と同じ知らせ方で知らせる
    second = line(repo, "next")
    assert second.returncode == 0, second.stdout + second.stderr
    assert state(b)["waiting_on"] == written  # 時刻も同じ（書き直さない）
    assert "NOTE: Slack の MCP" not in second.stdout and f"waiting: {b.name}" in second.stdout
    assert [x for x in runs() if x["kind"] == "block" and x["spec"] == b.name] == []


def test_next_rewrites_the_waiting_reason_and_notifies_when_the_reason_changes(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M", text=SLACK)
    queue(repo, b)
    block_it(a)
    line(repo, "next")
    old = state(b)["waiting_on"]
    set_phase(b, after="2026-01-01-no-such-spec")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    reason = waits_with(b, "2026-01-01-no-such-spec")
    assert reason != old["reason"] and "NOTE: Slack の MCP" in r.stdout


def test_next_starts_the_waiting_spec_once_its_dependency_is_done_and_clears_the_reason(repo, tmp_path):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    line(repo, "next")
    line(repo, "next")
    waits_with(b, a.name)
    set_phase(a, phase="done", done_at=time.time())  # 依る spec が着手できる状態に戻った
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and not state(b).get("waiting_on"), state(b)


def test_next_keeps_a_spec_without_spec_md_on_this_branch_queued_with_the_reason_and_starts_the_following_one(repo):
    """Issue 370: 同じ worktree でブランチを替えると、追っていない state.json だけが残り spec.md が無い spec が行列に残る。
    traceback で落ちず、その spec を理由つきで待たせ、次の spec に着手する。
    範囲: lineup.py next の行列の読み方と、Stop hook・見回り役・目的の spec の求めが数える「着手できる spec」（startable）と、目的の spec の求めがその spec を、依る spec によらず待ちに数えること（その間は目的の spec の求めを出さない）。想定する脅威: 事故（ブランチの切り替え）だけで、敵対的な入力は見ない。
    やらないこと: 上の範囲の外で spec.md を読むところ（status・朝の報告・知らせ・目的の spec の残りの数え方）は直さない。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "spec.md").unlink()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Traceback" not in r.stderr, r.stderr
    waits_with(a, "spec.md")
    assert state(b)["phase"] == "building"


def test_next_skips_a_recorded_spec_without_state_json_with_the_reason_and_starts_the_following_one(repo):
    """Issue 375: 記録した spec の state.json が無い（ブランチを替えた・worktree を消した）と traceback で落ち、残りも止まる。
    どの spec かと理由を 1 行出して飛ばし、次の spec に着手する。
    範囲: lineup.py の specs（next の行列の読み方）。想定する脅威: 事故（ブランチの切り替え・worktree の削除）だけ。
    やらないこと: Stop hook・autopilot.py など、ほかの記録の読み手は直さない。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "state.json").unlink()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Traceback" not in r.stderr, r.stderr
    assert any(a.name in x and "state.json" in x for x in r.stdout.splitlines()), r.stdout
    assert state(b)["phase"] == "building"


@pytest.mark.parametrize("body", ["{broken", "[]", "", "null", "dir"], ids=["broken", "not_dict", "empty", "null", "a_directory"])
def test_next_stops_without_starting_anything_when_a_recorded_state_json_is_unreadable(repo, body):
    """state.json があるのに読めない（壊れた・dict でない・ディレクトリ）spec は自走中かもしれないので、飛ばさずに ERROR の 1 行で止まる（traceback にしない）。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "state.json").unlink()
    if body == "dir":
        (a / "state.json").mkdir()
    else:
        (a / "state.json").write_text(body, encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert any(x.startswith("ERROR") and a.name in x and "state.json" in x for x in r.stdout.splitlines()), r.stdout
    assert state(b)["phase"] == "queued"


def test_next_skips_a_recorded_spec_whose_directory_became_a_file(repo):
    """記録したパスがファイルになった（NotADirectoryError）spec も、state.json が無い spec と同じく飛ばす。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    shutil.rmtree(a)
    a.write_text("", encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert any(x.startswith("skipped") and a.name in x for x in r.stdout.splitlines()), r.stdout
    assert state(b)["phase"] == "building"


def test_next_keeps_the_spec_depending_on_a_skipped_spec_queued_with_the_reason_until_it_returns(repo):
    """依る spec の state.json が無いときは、戻らない block にせず、その理由で queued のまま待たせる。戻して依る spec が終われば着手する。"""
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    saved = (a / "state.json").read_text(encoding="utf-8")
    (a / "state.json").unlink()
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert state(b)["phase"] == "queued", state(b)
    waits_with(b, "state.json")
    assert a.name in state(b)["waiting_on"]["reason"]
    (a / "state.json").write_text(saved, encoding="utf-8")
    set_phase(a, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and not state(b).get("waiting_on"), state(b)


def test_next_waits_on_the_missing_spec_md_before_the_blocked_dependency(repo):
    """spec.md の無い spec に block の依る spec があっても、知らせ（spec.md を読む）に届く前に spec.md の理由で待たせる。"""
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    (b / "spec.md").unlink()
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    waits_with(b, "spec.md")


def test_demand_and_the_stop_hook_do_not_count_a_spec_without_spec_md(repo):
    """next が待たせる spec を、Stop hook と見回り役も着手できるものに数えない（数えると next を求め続ける）。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    a = spec(repo, "a")
    queue(repo, a)
    assert lineup.demand([(a, state(a))], set()) is not None
    (a / "spec.md").unlink()
    assert lineup.demand([(a, state(a))], set()) is None
    assert "lineup.py next" not in decision(repo).get("reason", "")


def test_next_clears_the_waiting_reason_when_it_no_longer_holds_and_passes_over_the_spec(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    line(repo, "next")
    waits_with(b, a.name)
    set_phase(a, phase="wait", wait={"reason": "確認", "at": time.time()})  # block でなくなり、人を待つ形に変わった
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "queued" and not state(b).get("waiting_on"), state(b)


def test_status_and_report_and_notify_of_a_waiting_spec_show_the_reason(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    line(repo, "next")
    reason = waits_with(b, a.name)
    status = run(repo, "status", str(b)).stdout
    assert reason in [x for x in status.splitlines() if "着手待ち" in x][0], status
    overnight = PLUGIN / "scripts" / "overnight.py"
    report = subprocess.run([sys.executable, str(overnight), "report", str(b)], cwd=repo, capture_output=True, text=True)
    assert report.returncode == 0, report.stdout + report.stderr
    assert reason in [x for x in report.stdout.splitlines() if x.startswith("人の判断を待つもの")][0], report.stdout
    note = subprocess.run([sys.executable, str(overnight), "notify", str(b)], cwd=repo, capture_output=True, text=True)
    assert note.returncode == 0 and reason in note.stdout, note.stdout + note.stderr


def test_status_and_report_ignore_a_stale_waiting_reason_when_the_spec_is_not_queued(repo):
    a = spec(repo, "a")
    queue(repo, a)
    stale = "古い待つ理由 stale-marker"
    set_phase(a, phase="wait", wait={"reason": "確認", "at": time.time()}, waiting_on={"reason": stale, "at": time.time()})
    assert stale not in run(repo, "status", str(a)).stdout
    report = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "overnight.py"), "report", str(a)], cwd=repo, capture_output=True, text=True)
    assert report.returncode == 0 and stale not in report.stdout, report.stdout + report.stderr


def test_demand_does_not_count_a_spec_that_depends_on_a_blocked_spec(repo):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    assert lineup.demand([(a, state(a)), (b, state(b))], set()) is not None
    block_it(a)
    assert lineup.demand([(a, state(a)), (b, state(b))], set()) is None


def test_stop_hook_does_not_demand_next_for_a_spec_waiting_on_a_blocked_dependency(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    assert "lineup.py next" not in decision(repo).get("reason", "")


def test_next_passes_over_a_spec_whose_dependency_is_waiting_for_a_person(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    c = spec(repo, "c")
    queue(repo, b, c)
    set_phase(a, phase="wait", wait={"reason": "確認", "at": time.time()})
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "queued" and state(c)["phase"] == "building"


def test_next_starts_a_dependent_spec_on_top_of_its_dependency(repo, tmp_path):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    assert line(repo, "next").returncode == 0
    (repo / "core.js").write_text("// a\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "core.js"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "impl a"], cwd=repo, check=True)
    tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    set_phase(a, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and state(b)["start"] == tip
    assert subprocess.run(["git", "merge-base", "--is-ancestor", tip, "HEAD"], cwd=wb).returncode == 0


def test_next_blocks_a_dependent_spec_that_cannot_be_put_on_its_dependency(repo, tmp_path):
    note = Path("docs") / "adr" / "note.md"  # docs の下だけを追う repo（既存の repo の検査に入らない）
    (repo / note).parent.mkdir(parents=True)
    (repo / note).write_text("0\n", encoding="utf-8")
    subprocess.run([*GIT, "add", str(note)], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    (wb / note).write_text("dirty\n", encoding="utf-8")  # 追っているファイルの、commit していない変更
    (repo / note).write_text("a\n", encoding="utf-8")
    subprocess.run([*GIT, "commit", "-q", "-am", "impl a"], cwd=repo, check=True)
    set_phase(a, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "blocked" and "載せ" in state(b)["blocked"]["reason"]


def tracked_dependent(repo, tmp_path):
    """a に着手し、b（a に依る）の spec の置き場を commit した worktree を作り、a を終えて返す。返すのは (a, b, wb, a の先端)。"""
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    subprocess.run([*GIT, "add", "docs/specs"], cwd=wb, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "spec b"], cwd=wb, check=True)
    assert line(repo, "next").returncode == 0
    (repo / "core.js").write_text("// a\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "core.js"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "impl a"], cwd=repo, check=True)
    tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    set_phase(a, phase="done", done_at=time.time())
    return a, b, wb, tip


def head_of(root):
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def test_next_commits_the_uncommitted_change_under_docs_specs_and_puts_the_spec_on_its_dependency(repo, tmp_path):
    a, b, wb, tip = tracked_dependent(repo, tmp_path)
    with (b / "tasks.md").open("a", encoding="utf-8") as f:  # 追跡済みの tasks.md の、commit していない変更（state.json は init が git の管理から外す）
        f.write("keep-this-change\n")
    other = wb / "docs" / "specs" / "other-child"  # 同じ worktree に置いたほかの子の spec の置き場（未追跡）
    other.mkdir()
    (other / "spec.md").write_text("# other\n", encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and state(b)["start"] == tip, (state(b).get("blocked"), r.stderr)  # Issue 249: 落ちたら git の stderr も出す
    assert subprocess.run(["git", "merge-base", "--is-ancestor", tip, "HEAD"], cwd=wb).returncode == 0
    commits = subprocess.run(["git", "rev-list", f"{tip}..HEAD"], cwd=wb, capture_output=True, text=True).stdout.split()
    rel = f"docs/specs/{b.name}/tasks.md"
    assert any("keep-this-change" in subprocess.run(["git", "show", f"{c}:{rel}"], cwd=wb, capture_output=True, text=True).stdout
               for c in commits), "変更した tasks.md の中身が commit に残らない"
    tracked = subprocess.run(["git", "ls-files", "docs/specs/other-child"], cwd=wb, capture_output=True, text=True).stdout
    assert tracked == "" and (other / "spec.md").read_text(encoding="utf-8") == "# other\n"  # 未追跡のまま残る


def test_next_still_blocks_when_a_tracked_file_outside_docs_specs_is_also_changed(repo, tmp_path):
    a, b, wb, tip = tracked_dependent(repo, tmp_path)
    (wb / "README.md").write_text("0\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "README.md"], cwd=wb, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "readme"], cwd=wb, check=True)
    (wb / "README.md").write_text("dirty\n", encoding="utf-8")  # 置き場の外の、追跡済みのファイルの変更
    with (b / "tasks.md").open("a", encoding="utf-8") as f:  # docs/specs の、追跡済みのファイルの変更
        f.write("keep-this-change\n")
    head = head_of(wb)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "blocked" and "載せ" in state(b)["blocked"]["reason"]
    assert head_of(wb) == head  # docs/specs の分も commit しない


def test_next_blocks_without_no_verify_when_the_commit_before_the_rebase_fails(repo, tmp_path):
    a, b, wb, tip = tracked_dependent(repo, tmp_path)
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    with (b / "tasks.md").open("a", encoding="utf-8") as f:  # docs/specs の、追跡済みのファイルの変更
        f.write("keep-this-change\n")
    head = head_of(wb)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "blocked" and "載せ" in state(b)["blocked"]["reason"]
    assert head_of(wb) == head


# --- 依る spec は state.json に名前で書く ---

def test_queue_writes_only_the_directory_name_of_the_dependency_to_state_json(repo, tmp_path):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    assert state(b)["after"] == a.name and "/" not in state(b)["after"]
    raw = (b / "state.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in raw and str(repo) not in raw and str(a.resolve()) not in raw


def test_next_starts_a_dependent_spec_in_another_worktree_from_the_name_in_state_json(repo, tmp_path):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    assert state(b)["after"] == a.name
    assert line(repo, "next").returncode == 0
    set_phase(a, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building"


def test_next_still_reads_an_absolute_path_left_in_after_by_the_earlier_version(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    block_it(a)
    set_phase(b, after=str(a.resolve()))
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    waits_with(b, a.name, "block")


def test_next_keeps_a_dependent_spec_queued_when_its_dependency_is_not_in_the_session_record(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    set_phase(b, after="2026-01-01-no-such-spec")
    before = runs()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    waits_with(b, "2026-01-01-no-such-spec", "1 本に決められない")
    assert runs() == before


def test_next_keeps_a_dependent_spec_queued_when_its_dependency_name_matches_two_specs(repo, tmp_path):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    twin = spec(wb, "a")
    assert twin.name == a.name
    queue(wb, twin)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    set_phase(twin, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    waits_with(b, a.name, "1 本に決められない")


def test_demand_does_not_count_a_dependent_spec_whose_dependency_cannot_be_found(repo):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    assert lineup.demand([(a, state(a)), (b, state(b))], set()) is not None  # 依る spec が引けるうちは、着手できるものに数える
    set_phase(b, after="2026-01-01-no-such-spec")
    assert lineup.demand([(a, state(a)), (b, state(b))], set()) is None


def test_stop_hook_does_not_demand_next_for_a_dependent_spec_whose_dependency_cannot_be_found(repo):
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    assert "lineup.py next" in decision(repo).get("reason", "")  # b は a が終わったので着手できる
    set_phase(b, after="2026-01-01-no-such-spec")
    reason = decision(repo).get("reason", "")
    assert "lineup.py next" not in reason and "読めない" not in reason


# --- 依る spec が done・block で記録から外れた後も、enqueue で repo の外に書いた対から引く ---

def finish(repo, d):
    """next で着手した spec を、実物の cmd_done で終える（記録から外れる）。"""
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    assert str(d.resolve()) not in record()


def dependent_pair(repo, tmp_path, same_worktree):
    """a（依る spec）と、a に依る b を承認し、a に着手して返す。b は別の worktree のこともある。"""
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    home = repo
    if not same_worktree:
        home = tmp_path / "wb"
        subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(home)], cwd=repo, check=True)
    b = spec(home, "b", after=a, size="M")
    queue(home, b)
    assert line(repo, "next").returncode == 0 and state(a)["phase"] == "building"
    return a, b


@pytest.mark.parametrize("same_worktree", [True, False], ids=["same_worktree", "other_worktree"])
def test_next_starts_a_dependent_spec_after_cmd_done_dropped_its_dependency_from_the_record(repo, tmp_path, same_worktree):
    a, b = dependent_pair(repo, tmp_path, same_worktree)
    finish(repo, a)
    if not same_worktree:  # 載せ替えで a の commit が持ち込む ADR を、b の worktree の未追跡の写しが塞がないようにする
        (b.parents[2] / "docs" / "adr" / "2026-01-01-game.md").unlink()
    assert "lineup.py next" in decision(repo).get("reason", "")  # Stop hook も b を着手できるものに数える
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and state(b)["after"] == a.name, state(b).get("blocked", {}).get("reason")


def done_dependency(repo, name_of=lambda a: a.name):
    """a に着手して done にし（記録から外れる）、a と、a に依る b（依る spec の名前は name_of(a)）を返す。
    b は a が done になる前に作る（done の後は repo が既存になり、M の spec に影響範囲の節が要る）。b はまだ承認しない。"""
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    b = spec(repo, "b", after=type("Name", (), {"name": name_of(a)}), size="M")
    queue(repo, a)
    assert line(repo, "next").returncode == 0 and state(a)["phase"] == "building"
    finish(repo, a)
    return a, b


def lineup_pairs():
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import after
    return after.pairs()


def test_queue_accepts_a_dependency_that_cmd_done_dropped_from_the_record_and_next_starts_on_it(repo):
    a, b = done_dependency(repo)
    queue(repo, b)  # 依る spec が記録に無くても、同じ置き場の done の spec を引いて通る
    assert state(b)["phase"] == "queued" and state(b)["after"] == a.name
    assert lineup_pairs()[str(b.resolve())] == str(a.resolve())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building" and state(b)["after"] == a.name, state(b).get("blocked", {}).get("reason")


@pytest.mark.parametrize("case", ["no_such_spec", "not_done", "unreadable_state", "state_not_a_dict", "path_with_slash", "dot_dot"])
def test_queue_refuses_a_dependency_missing_from_the_record_unless_it_is_a_done_spec_of_the_same_place(repo, case):
    name = {"no_such_spec": "2026-01-01-no-such-spec", "not_done": "2026-01-01-draft", "unreadable_state": "2026-01-01-broken",
            "state_not_a_dict": "2026-01-01-list", "dot_dot": ".."}.get(case)
    a, b = done_dependency(repo, lambda a: name or f"../specs/{a.name}")  # path_with_slash は置き場の外を経由して a の done を指す名前
    if case in ("not_done", "unreadable_state", "state_not_a_dict"):
        d = a.parent / name
        d.mkdir()
        (d / "state.json").write_text({"not_done": json.dumps({"phase": "blocked"}), "unreadable_state": "{", "state_not_a_dict": "[]"}[case], encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and r.stdout.strip().splitlines() == [f"ERROR: 依る spec {b_after(b)} がこのセッションの記録に無い。依る spec を先に承認する"], r.stdout
    assert state(b)["phase"] == "discovery" and str(b.resolve()) not in lineup_pairs()


def b_after(b):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import after
    return after.after_name(b)


def test_next_keeps_a_dependent_spec_queued_after_cmd_block_dropped_its_dependency_from_the_record(repo, tmp_path):
    a, b = dependent_pair(repo, tmp_path, True)
    r = run(repo, "block", str(a), "--req", "R1", "--reason", "x", "--evidence", "y")
    assert r.returncode == 0, r.stdout + r.stderr
    assert str(a.resolve()) not in record()
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    waits_with(b, "が block")
    assert [x for x in runs() if x["kind"] == "block" and x["spec"] == b.name] == []


@pytest.mark.parametrize("end", ["done", "block"])
def test_no_state_json_of_the_dependent_pair_holds_a_local_path_after_queue_start_and_end(repo, tmp_path, end):
    """同じ種類（state.json に手元のパスが入る）の洗い出し: 承認・着手・依る spec の終わり・次の着手か block を通しても、
    両方の state.json のどこにも絶対パスが入らない。"""
    a, b = dependent_pair(repo, tmp_path, False)
    if end == "done":
        finish(repo, a)
        (b.parents[2] / "docs" / "adr" / "2026-01-01-game.md").unlink()
    else:
        assert run(repo, "block", str(a), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    assert line(repo, "next").returncode == 0
    assert state(b)["phase"] == ("building" if end == "done" else "queued")  # block の後は待つ理由を書いて queued のまま
    for d in (a, b):
        raw = (d / "state.json").read_text(encoding="utf-8")
        assert str(tmp_path) not in raw and str(repo) not in raw and str(Path.home()) not in raw, d.name


def test_next_keeps_queued_when_the_pair_written_at_the_queue_names_another_spec_than_after(repo, tmp_path):
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    set_phase(b, after="2026-01-01-no-such-spec")  # 対の先の名前が after と違うので使わない
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    waits_with(b, "2026-01-01-no-such-spec")


@pytest.mark.parametrize("as_file", [False, True], ids=["removed", "became_a_file"])
def test_next_blocks_when_the_dependency_directory_of_the_pair_is_gone(repo, tmp_path, as_file):
    """記録から外れた依る spec の state.json が無い（ディレクトリが消えた・ファイルになった）ときは、戻らない待ちとして、その事実を理由に block する。"""
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    shutil.rmtree(a)
    if as_file:
        a.write_text("", encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and a.name in reason and "state.json が無い" in reason and "1 本に決められない" not in reason, reason


@pytest.mark.parametrize("how", ["broken", "removed"])
def test_next_reads_each_row_again_when_a_state_json_changes_after_the_first_read(repo, monkeypatch, how):
    """1 回目の読みの後に state.json が壊れたら、何にも着手せずに ERROR で止まる。消えたら、それを飛ばし、それに依る spec を待たせる。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    real, calls = lineup.specs, []

    def change_after_first(session, tell=False):
        got = real(session, tell)
        calls.append(1)
        if len(calls) == 1:
            if how == "broken":
                (a / "state.json").write_text("{broken", encoding="utf-8")
            else:
                (a / "state.json").unlink()
        return got

    monkeypatch.setattr(lineup, "specs", change_after_first)
    r = line(repo, "next")
    assert "Traceback" not in r.stderr, r.stdout + r.stderr
    if how == "broken":
        assert r.returncode == 1 and any(x.startswith("ERROR") and a.name in x for x in r.stdout.splitlines()), r.stdout
        assert state(b)["phase"] == "queued"
    else:
        assert r.returncode == 0, r.stdout + r.stderr
        assert any(x.startswith("skipped") and a.name in x for x in r.stdout.splitlines()), r.stdout
        assert state(b)["phase"] == "queued"
        waits_with(b, "state.json")


def test_next_stops_on_a_deeply_nested_state_json_without_a_traceback(repo):
    """深い入れ子の state.json も ERROR の 1 行で止まる（今の Python の json.loads は JSONDecodeError を上げる。版で RecursionError になっても、specs は Exception で受ける）。"""
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "state.json").write_text("[" * 100000, encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert any(x.startswith("ERROR") and a.name in x for x in r.stdout.splitlines()), r.stdout
    assert state(b)["phase"] == "queued"


def test_demand_does_not_count_a_dependent_spec_whose_dependency_directory_of_the_pair_is_gone(repo, tmp_path):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    assert lineup.demand([(b, state(b))], set()) is not None
    shutil.rmtree(a)
    assert lineup.demand([(b, state(b))], set()) is None


BROKEN_PAIRS = [("{broken", "lineup-after.json が読めない"), ("", "lineup-after.json が読めない"),
                ("[]", "lineup-after.json の形が読めない"), ("null", "lineup-after.json の形が読めない"),
                ('"x"', "lineup-after.json の形が読めない"), ('{"/x": 1}', "lineup-after.json の形が読めない")]
BROKEN_STATES = ["{broken", "", "[]", "null"]


def broken_pairs(repo, tmp_path, content):
    """a を done で記録から外し、repo の外の対のファイルを content に書き換える。"""
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json").write_text(content, encoding="utf-8")
    return a, b


def broken_dependency_state(repo, tmp_path, content):
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    (a / "state.json").write_text(content, encoding="utf-8")
    return a, b


@pytest.mark.parametrize("content,phrase", BROKEN_PAIRS)
def test_next_blocks_with_the_reason_that_lineup_after_json_cannot_be_read(repo, tmp_path, content, phrase):
    a, b = broken_pairs(repo, tmp_path, content)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and phrase in reason and "記録に無いか" not in reason, reason
    assert str(repo) not in reason and str(Path.home()) not in reason  # 利用する repo では、追ったままの state.json が commit されうるので、手元のパスを書かない


@pytest.mark.parametrize("content,phrase", BROKEN_PAIRS)
def test_next_blocks_with_the_reason_that_lineup_after_json_cannot_be_read_when_the_dependency_name_is_twice_in_the_record(
        repo, tmp_path, content, phrase):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    other = tmp_path / "other"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "o", str(other)], cwd=repo, check=True)
    twin = spec(other, "a")
    queue(other, twin)
    b = spec(repo, "b", after=a, size="M")
    queue(repo, b)
    set_phase(a, phase="done", done_at=time.time())
    set_phase(twin, phase="done", done_at=time.time())
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json").write_text(content, encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and phrase in reason and "記録に無いか" not in reason, reason
    assert str(repo) not in reason and str(Path.home()) not in reason


@pytest.mark.parametrize("content,phrase", BROKEN_PAIRS)
def test_stop_hook_says_the_line_cannot_be_read_when_lineup_after_json_is_broken(repo, tmp_path, content, phrase):
    broken_pairs(repo, tmp_path, content)
    out = decision(repo)
    assert out.get("decision") == "block" and "行列を読めない" in out["reason"], out


@pytest.mark.parametrize("content", BROKEN_STATES)
def test_next_blocks_with_the_reason_that_the_state_json_of_the_dependency_cannot_be_read(repo, tmp_path, content):
    a, b = broken_dependency_state(repo, tmp_path, content)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and f"依る spec {a.name} の state.json が読めない" in reason and "記録に無いか" not in reason, reason
    assert str(repo) not in reason and str(Path.home()) not in reason


@pytest.mark.parametrize("content", BROKEN_STATES)
def test_stop_hook_says_the_line_cannot_be_read_when_the_state_json_of_the_dependency_is_broken(repo, tmp_path, content):
    broken_dependency_state(repo, tmp_path, content)
    out = decision(repo)
    assert out.get("decision") == "block" and "行列を読めない" in out["reason"], out


def test_concurrent_queues_keep_every_pair_written_to_the_file_outside_the_repo(repo):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import autopilot; from pathlib import Path; "
            "autopilot.remember(Path(sys.argv[2]), Path(sys.argv[3]))")
    procs = [subprocess.Popen([sys.executable, "-c", code, str(PLUGIN / "scripts"), f"/x/later-{i}", f"/y/dep-{i}"])
             for i in range(8)]
    assert [p.wait(timeout=60) for p in procs] == [0] * 8
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup

    assert lineup.pairs() == {f"/x/later-{i}": f"/y/dep-{i}" for i in range(8)}


# --- 依る spec の lint（承認の前は書式だけ、着手で突き合わせる） ---

LATER = "- 変える: `src/lines.js:1`（`countLines`）\n"  # 前の spec が作るファイル（init の時点に無い）


def dependent(repo, impact=LATER, size="- 大きさ: M", premise=None):
    existing_repo(repo)
    a = spec(repo, "a", size="M", text=GOOD_SPEC + EXISTING_SECTIONS)
    d = init_spec(repo, "b")
    text = GOOD_SPEC.replace("- 大きさ: S", f"{size}\n- 依る spec: {a.name}") + EXISTING_SECTIONS.replace(
        "- 変える: `src/board.js:12`（`clearLines`）\n", impact)
    if premise:
        text = text.replace("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", premise)
    (d / "spec.md").write_text(text, encoding="utf-8")
    return a, d


def test_lint_of_a_dependent_spec_does_not_match_paths_against_the_init_commit(repo):
    _, b = dependent(repo)
    r = run(repo, "lint", str(b))
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("kw, word", [
    ({"impact": "- 変える src/lines.js\n"}, "影響範囲の行の形"),
    ({"size": ""}, "大きさ"),
    ({"premise": "- 前提: 盤面は消える\n  - 見た: なにか"}, "前提の行の形"),
])
def test_a_dependent_spec_is_not_queued_with_a_broken_format(repo, kw, word):
    a, b = dependent(repo, **kw)
    queue(repo, a)
    r = run(repo, "approve", str(b), "--by", "OK", "--queue")
    assert r.returncode == 1 and word in r.stdout, r.stdout
    assert state(b)["phase"] == "discovery"


def test_a_dependent_spec_with_a_good_format_is_queued(repo):
    a, b = dependent(repo)
    queue(repo, a, b)
    assert state(b)["phase"] == "queued"


def test_a_dependent_spec_is_approved_only_into_the_queue(repo):
    a, b = dependent(repo)
    queue(repo, a)
    r = run(repo, "approve", str(b), "--by", "OK")
    assert r.returncode == 1 and "--queue" in r.stdout + r.stderr and state(b)["phase"] == "discovery"


def test_next_starts_a_dependent_spec_on_the_head_of_a_dependency_waiting_for_review(repo, tmp_path, gh):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    b = spec(wb, "b", after=a, size="M")
    queue(wb, b)
    assert line(repo, "next").returncode == 0
    (repo / "core.js").write_text("// a\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "core.js"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "impl a"], cwd=repo, check=True)
    tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    gh.answers("pr view", [{"out": {"reviewDecision": "REVIEW_REQUIRED", "headRefOid": tip}}] * 2)
    assert line(repo, "hold", str(a), "--pr", "7").returncode == 0
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "wait" and state(b)["phase"] == "building" and state(b)["start"] == tip
    assert subprocess.run(["git", "merge-base", "--is-ancestor", tip, "HEAD"], cwd=wb).returncode == 0


def large_dependent_on_a_done_spec(repo, tmp_path, extra_impact="", premise=None):
    """a を着手して done にし、a の先端に 6 つのファイルを足してから、それらを `- 変える:` に書いた b（申告 M・依る spec a）を queue に入れた状態にする。"""
    existing_repo(repo)
    a = spec(repo, "a", size="M", text=GOOD_SPEC + EXISTING_SECTIONS)
    queue(repo, a)
    wb = tmp_path / "wb"
    subprocess.run([*GIT, "worktree", "add", "-q", "-b", "b", str(wb)], cwd=repo, check=True)
    impact = "".join(f"- 変える: `src/m{i}.js:1`（`f{i}`）\n" for i in range(6)) + extra_impact
    b = spec(wb, "b", after=a, size="M", text=GOOD_SPEC + EXISTING_SECTIONS.replace(
        "- 変える: `src/board.js:12`（`clearLines`）\n", impact))
    if premise:
        text = (b / "spec.md").read_text(encoding="utf-8")
        (b / "spec.md").write_text(text.replace("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", premise), encoding="utf-8")
    queue(wb, b)
    assert line(repo, "next").returncode == 0 and state(a)["phase"] == "building"
    for i in range(6):
        (repo / "src" / f"m{i}.js").write_text(f"function f{i}() {{}}\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "src"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "impl a"], cwd=repo, check=True)
    set_phase(a, phase="done", done_at=time.time())
    return a, b


def test_next_starts_a_dependent_spec_counted_large_at_start_and_says_to_split_the_pr_in_a_note(repo, tmp_path):
    _, b = large_dependent_on_a_done_spec(repo, tmp_path)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building", state(b).get("blocked")
    notes = [x for x in r.stdout.splitlines() if x.startswith("NOTE: 大きさが L になった。PR は 1 本にせず")]
    assert len(notes) == 1 and "（申告 M・数えた大きさ L（変える 6・" in notes[0], r.stdout
    assert "started:" in r.stdout


TIP_NOTE = "NOTE: 着手の時点の照合: "
TIP_NOTE_END = "（依る spec の先端と合わない。tasks.md のタスクのメモに写す）"


def tip_notes(out):
    """着手の出力の、依る spec の先端との照合の NOTE の行。"""
    return [x for x in out.splitlines() if x.startswith(TIP_NOTE)]


def test_next_starts_a_dependent_spec_with_a_note_when_a_changed_path_is_not_on_the_tip_and_does_not_count_large(repo, tmp_path):
    _, b = large_dependent_on_a_done_spec(repo, tmp_path, extra_impact="- 変える: `src/nowhere.js:1`（`g`）\n")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building", state(b).get("blocked")
    notes = tip_notes(r.stdout)
    assert len(notes) == 1 and "src/nowhere.js" in notes[0] and "依る spec の先端" in notes[0], r.stdout
    assert "照合の起点の commit " + state(b)["start"][:12] in notes[0] and notes[0].endswith(TIP_NOTE_END), notes[0]
    assert "started:" in r.stdout and "NOTE: 大きさが L になった" not in r.stdout  # 影響範囲の ERROR があると lint は大きさを数えない


def test_next_starts_a_dependent_spec_with_a_note_when_a_premise_path_is_not_on_the_tip_of_the_dependency(repo, tmp_path):
    _, b = large_dependent_on_a_done_spec(repo, tmp_path, premise="- 前提: 盤面は消える\n  - path: src/nowhere.js")
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(b)["phase"] == "building", state(b).get("blocked")
    notes = tip_notes(r.stdout)
    assert len(notes) == 1 and "src/nowhere.js" in notes[0] and "依る spec の先端" in notes[0], r.stdout
    assert "照合の起点の commit " + state(b)["start"][:12] in notes[0] and notes[0].endswith(TIP_NOTE_END), notes[0]
    assert "NOTE: 大きさが L になった" in r.stdout  # 前提の path の ERROR では lint は大きさを数える（数えないのは影響範囲の ERROR のとき）


# --- レビュー待ち ---

def building_with_pr(repo, gh, decision="REVIEW_REQUIRED"):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0
    gh.answers("pr view", [{"out": {"reviewDecision": decision, "headRefOid": "h1"}}])
    r = line(repo, "hold", str(a), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    return a, b


def test_hold_sets_a_review_wait_aside_and_next_starts_the_following_spec(repo, gh):
    a, b = building_with_pr(repo, gh)
    w = state(a)["wait"]
    assert state(a)["phase"] == "wait" and w["kind"] == "review" and w["pr"] == 7 and w["head"] == "h1"
    assert line(repo, "next").returncode == 0
    assert state(b)["phase"] == "building" and state(a)["phase"] == "wait"


def test_next_takes_an_approved_review_back_before_the_following_spec(repo, gh):
    a, b = building_with_pr(repo, gh)
    gh.answers("pr view", [{"out": {"reviewDecision": "APPROVED", "headRefOid": "h1"}}])
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(b)["phase"] == "queued"


def test_next_does_not_take_back_a_review_approved_on_another_head(repo, gh):
    a, b = building_with_pr(repo, gh)
    gh.answers("pr view", [{"out": {"reviewDecision": "APPROVED", "headRefOid": "h2"}}])
    assert line(repo, "next").returncode == 0
    assert state(a)["phase"] == "wait" and state(b)["phase"] == "building"


def test_next_takes_the_review_wait_back_when_nothing_is_queued(repo, gh):
    a, b = building_with_pr(repo, gh)
    set_phase(b, phase="done", done_at=time.time())
    gh.answers("pr view", [{"out": {"reviewDecision": "REVIEW_REQUIRED", "headRefOid": "h1"}}])
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and "await" in r.stdout


# --- Stop hook ---

def decision(repo):
    r = stop_hook(repo)
    return json.loads(r.stdout) if r.stdout.strip() else {}


def test_stop_hook_demands_next_while_queued_specs_remain(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    out = decision(repo)
    assert out.get("decision") == "block" and "lineup.py next" in out["reason"]
    set_phase(a, phase="done", done_at=time.time())
    out = decision(repo)
    assert out.get("decision") == "block" and "lineup.py next" in out["reason"]


def test_stop_hook_demands_a_block_for_a_spec_past_twice_its_budget_while_specs_are_queued(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0
    set_phase(a, approved_at=time.time() - 3 * 30 * 60)
    out = decision(repo)
    assert out.get("decision") == "block" and "block" in out["reason"] and "lineup.py next" in out["reason"]


def test_stop_hook_lets_a_person_wait_alone_go(repo):
    a = spec(repo, "a")
    queue(repo, a)
    assert line(repo, "next").returncode == 0
    set_phase(a, phase="wait", wait={"reason": "確認", "at": time.time()})
    assert decision(repo).get("decision") != "block"


def test_stop_hook_demands_next_for_a_review_wait_left_alone(repo, gh):
    a, b = building_with_pr(repo, gh)
    set_phase(b, phase="done", done_at=time.time())
    out = decision(repo)
    assert out.get("decision") == "block" and "lineup.py next" in out["reason"]


# --- 再開 ---

def test_session_start_and_status_show_a_queued_spec(repo):
    a = spec(repo, "a")
    queue(repo, a)
    r = subprocess.run([sys.executable, str(START)], input=json.dumps({"cwd": str(repo), "session_id": "s1", "source": "compact"}),
                       capture_output=True, text=True, cwd=repo)
    ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    assert a.name in ctx and "lineup.py next" in ctx
    assert "lineup.py next" in run(repo, "status", str(a)).stdout


def test_adopt_takes_over_a_queued_spec(repo):
    a = spec(repo, "a")
    queue(repo, a)
    r = run(repo, "adopt", str(a), session="s2")
    assert r.returncode == 0, r.stdout + r.stderr
    assert str(a.resolve()) in record("s2")


# --- 載せ替えの fetch が、設定の prune で remote の ref を消さない（Issue #202） ---

def _g(cwd, *args):
    out = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                          *args], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def _origin_and_clone(tmp_path, prune_key):
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    _g(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _g(tmp_path, "clone", "-q", str(origin), str(clone))
    _g(clone, "config", prune_key, "true")
    _g(clone, "commit", "-q", "--allow-empty", "-m", "base")
    _g(clone, "push", "-q", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/child")
    _g(clone, "fetch", "-q", "--no-prune")
    return origin, clone


@pytest.mark.parametrize("prune_key", ["fetch.prune", "remote.origin.prune"])
def test_put_on_fetch_keeps_remote_refs_even_when_prune_is_configured(tmp_path, prune_key):
    """マージ後に remote で消えたブランチの refs/remotes を、設定の prune で消さない。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    origin, clone = _origin_and_clone(tmp_path, prune_key)
    _g(origin, "update-ref", "-d", "refs/heads/child")  # マージ後に remote で消えたブランチ
    base = _next_on_origin(origin)

    lineup.put_on(clone, base)

    _g(clone, "cat-file", "-e", f"{base}^{{commit}}")  # fetch が走った
    assert _g(clone, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/child") == "refs/remotes/origin/child"


def _next_on_origin(origin):
    tree = _g(origin, "hash-object", "-t", "tree", "--stdin", "-w")  # origin にだけある commit
    base = _g(origin, "commit-tree", tree, "-p", "main", "-m", "next")
    _g(origin, "update-ref", "refs/heads/next", base)
    return base


def test_put_on_says_the_fetch_failed_without_writing_local_paths(tmp_path):
    """理由は commit される state.json に残るので、git の stderr（手元のパスを含む）を入れない。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    _, clone = _origin_and_clone(tmp_path, "fetch.prune")
    _g(clone, "remote", "set-url", "origin", str(tmp_path / "missing.git"))

    err = lineup.put_on(clone, "1" * 40)

    assert err and "fetch できない" in err and str(tmp_path) not in err


def test_put_on_says_the_fetch_failed_when_it_times_out(tmp_path, monkeypatch):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    _, clone = _origin_and_clone(tmp_path, "fetch.prune")
    real = lineup.git

    def slow(root, *args):
        if args[0] == "fetch":
            raise subprocess.TimeoutExpired(["git", *args], 120)
        return real(root, *args)
    monkeypatch.setattr(lineup, "git", slow)

    err = lineup.put_on(clone, "1" * 40)

    assert err and "fetch できない（timeout）" in err


def test_put_on_goes_on_when_the_fetch_fails_but_the_base_arrived(tmp_path, monkeypatch):
    """fetch は object を取り込んでから ref を書き換えるので、ref の書き換えだけが失敗しても base は届いている。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    origin, clone = _origin_and_clone(tmp_path, "fetch.prune")
    base = _next_on_origin(origin)
    lock = clone / ".git" / "refs" / "remotes" / "origin" / "next.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text("", encoding="utf-8")  # 別の git が ref を書いている途中
    real, codes = lineup.git, []

    def spy(root, *args):
        out = real(root, *args)
        if args[0] == "fetch":
            codes.append(out.returncode)
        return out
    monkeypatch.setattr(lineup, "git", spy)

    assert lineup.put_on(clone, base) is None
    assert codes and codes[0] != 0  # fetch は本当に失敗した（ref を files 形式で持つ repo の前提）
    _g(clone, "merge-base", "--is-ancestor", base, "HEAD")


def test_put_on_does_not_write_the_rebase_stderr_into_the_reason(tmp_path):
    """理由は commit される state.json に残るので、rebase の stderr（手元のパスを含みうる）も入れない。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    origin, clone = _origin_and_clone(tmp_path, "fetch.prune")
    base = _next_on_origin(origin)
    _g(clone, "fetch", "-q", "--no-prune")
    _g(clone, "commit", "-q", "--allow-empty", "-m", "local")  # base の祖先でない HEAD なので rebase が要る
    (clone / ".git" / "index.lock").write_text("", encoding="utf-8")  # rebase が手元のパスを出して失敗する

    err = lineup.put_on(clone, base)

    assert err and "載せ替えられない" in err and str(tmp_path) not in err


def test_block_does_not_write_local_paths_into_the_reason_of_state_json(repo, monkeypatch):
    import lineup
    import overnight
    a = spec(repo, "a")
    queue(repo, a)
    home = repo.parent
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(overnight, "notify", lambda d: None)
    root = repo.resolve()
    reason = (f"着手の時点で lint が通らない: fatal: Unable to create '{root}/.git/index.lock': File exists."
              f" / '{repo}/x' / '{home.resolve()}/other/y' / '{home}/z'")
    lineup.block(a, state(a), reason)
    got = state(a)["blocked"]["reason"]
    assert str(repo) not in got and str(root) not in got and str(home) not in got and str(home.resolve()) not in got
    assert "'<repo>/.git/index.lock'" in got and "'<repo>/x'" in got and "'~/other/y'" in got and "'~/z'" in got


def test_masked_replaces_the_root_of_the_main_worktree_seen_from_a_linked_worktree(repo, tmp_path, monkeypatch):
    import lineup
    _g(repo, "commit", "-q", "--allow-empty", "-m", "base")
    wt = tmp_path / "wt"
    _g(repo, "worktree", "add", "-q", str(wt))
    monkeypatch.setenv("HOME", str(tmp_path / "elsewhere"))
    got = lineup.masked(wt, f"'{repo}/.git/worktrees/wt/index.lock' / '{wt}/x'")
    assert str(tmp_path) not in got and "'<repo>/.git/worktrees/wt/index.lock'" in got and "'<repo>/x'" in got


def test_masked_replaces_a_symlinked_home_and_leaves_a_sibling_named_like_the_repo(repo, tmp_path, monkeypatch):
    import lineup
    link = tmp_path / "link"
    link.symlink_to(repo.parent)
    monkeypatch.setenv("HOME", str(link))
    got = lineup.masked(repo, f"'{link}/a' / '{repo}2/x' / '{repo}-old/y' / '{repo}.bak'")
    assert str(tmp_path) not in got and str(repo.parent) not in got
    assert "'~/a'" in got and "'~/repo2/x'" in got and "'~/repo-old/y'" in got and "'~/repo.bak'" in got and "<repo>" not in got


def test_masked_still_replaces_the_directory_when_git_cannot_be_called(repo, tmp_path, monkeypatch):
    import lineup

    def no_git(*a, **k):
        raise OSError("no git")
    monkeypatch.setattr(subprocess, "run", no_git)
    monkeypatch.setenv("HOME", str(tmp_path / "elsewhere"))
    assert lineup.masked(repo, f"'{repo}/x'") == "'<repo>/x'"


def test_masked_replaces_the_git_dir_of_a_worktree_made_from_a_bare_repo(tmp_path, monkeypatch):
    import lineup
    bare = tmp_path / "proj.git"
    _g(tmp_path, "init", "-q", "--bare", str(bare))
    tree = _g(bare, "hash-object", "-t", "tree", "-w", "--stdin")
    _g(bare, "update-ref", "refs/heads/main", _g(bare, "commit-tree", tree, "-m", "a"))
    wt = tmp_path / "w"
    _g(bare, "worktree", "add", "-q", str(wt), "main")
    monkeypatch.setenv("HOME", str(tmp_path / "elsewhere"))
    got = lineup.masked(wt, f"'{bare}/worktrees/w/index.lock' / '{wt}/x' / '{tmp_path}/other'")
    assert "'<git-dir>/worktrees/w/index.lock'" in got and "'<repo>/x'" in got and f"'{tmp_path}/other'" in got


# --- next が着手の前に origin を fetch する（Issue #227） ---

def _with_origin(repo, tmp_path, prune_key=None):
    """既存の repo に bare の origin をつなぐ。origin/main と origin/child（remote で後から消す用）を持ち、origin/HEAD は origin/main を指す。"""
    existing_repo(repo)
    origin = tmp_path / "origin.git"
    _g(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _g(repo, "remote", "add", "origin", str(origin))
    if prune_key:
        _g(repo, "config", prune_key, "true")
    _g(repo, "push", "-q", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/child")
    _g(repo, "fetch", "-q", "--no-prune")
    _g(repo, "remote", "set-head", "origin", "main")
    return origin


def _queued_spec(repo, slug="a"):
    d = spec(repo, slug, size="M", text=GOOD_SPEC + EXISTING_SECTIONS)
    queue(repo, d)
    return d


def _merge_previous_spec_into_origin_main(repo):
    """前の spec の 6 ファイルを、手元の branch と origin の main に入れる。手元の origin/main は、マージ前のままにする。"""
    stale = _g(repo, "rev-parse", "refs/remotes/origin/main")
    for i in range(6):
        (repo / f"prev{i}.py").write_text(f"# prev {i}\n", encoding="utf-8")
    _g(repo, "add", *[f"prev{i}.py" for i in range(6)])
    _g(repo, "commit", "-q", "-m", "previous spec")
    _g(repo, "push", "-q", "origin", "HEAD:refs/heads/main")
    _g(repo, "update-ref", "refs/remotes/origin/main", stale)


def test_next_fetches_origin_so_files_already_merged_into_main_are_not_counted_into_the_size(repo, tmp_path):
    _with_origin(repo, tmp_path)
    a = _queued_spec(repo)
    _merge_previous_spec_into_origin_main(repo)

    r = line(repo, "next")

    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building", state(a).get("blocked")
    assert "fetch に失敗" not in r.stdout


def test_next_fetches_once_per_repo_even_when_several_specs_are_tried(repo, tmp_path, monkeypatch):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    _with_origin(repo, tmp_path)
    a = _queued_spec(repo, "a")
    b = _queued_spec(repo, "b")
    (a / "spec.md").write_text((a / "spec.md").read_text(encoding="utf-8").replace("Enter", "Space"), encoding="utf-8")  # a は着手で block になり、次の b に進む
    fetches, real = [], lineup.git

    def spy(root, *args):
        if args[0] == "fetch":
            fetches.append(args)
        return real(root, *args)
    monkeypatch.setattr(lineup, "git", spy)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    monkeypatch.chdir(repo)

    assert lineup.cmd_next(None) == 0

    assert state(b)["phase"] == "building" and len(fetches) == 1 and "--no-prune" in fetches[0]


def test_next_says_the_fetch_failed_and_starts_the_spec_when_origin_cannot_be_reached(repo, tmp_path):
    _with_origin(repo, tmp_path)
    a = _queued_spec(repo)
    _g(repo, "remote", "set-url", "origin", str(tmp_path / "missing.git"))

    r = line(repo, "next")

    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building"
    said = [x for x in r.stdout.splitlines() if "fetch に失敗" in x]
    assert len(said) == 1 and "終了コード" in said[0] and str(tmp_path) not in said[0]


def test_next_says_the_fetch_timed_out_and_starts_the_spec(repo, tmp_path, monkeypatch, capsys):
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import lineup
    _with_origin(repo, tmp_path)
    a = _queued_spec(repo)
    real = lineup.git

    def slow(root, *args):
        if args[0] == "fetch":
            raise subprocess.TimeoutExpired(["git", *args], 120)
        return real(root, *args)
    monkeypatch.setattr(lineup, "git", slow)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    monkeypatch.chdir(repo)

    assert lineup.cmd_next(None) == 0

    assert state(a)["phase"] == "building"
    said = [x for x in capsys.readouterr().out.splitlines() if "fetch に失敗" in x]
    assert len(said) == 1 and "timeout" in said[0]


@pytest.mark.parametrize("prune_key", ["fetch.prune", "remote.origin.prune"])
def test_next_fetch_keeps_remote_refs_of_branches_deleted_on_origin_even_when_prune_is_configured(repo, tmp_path, prune_key):
    origin = _with_origin(repo, tmp_path, prune_key)
    a = _queued_spec(repo)
    _g(origin, "update-ref", "-d", "refs/heads/child")  # マージ後に remote で消えた子のブランチ
    _merge_previous_spec_into_origin_main(repo)
    tip = _g(origin, "rev-parse", "main")

    r = line(repo, "next")

    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building"
    assert _g(repo, "rev-parse", "refs/remotes/origin/main") == tip  # fetch は走った
    assert _g(repo, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/child") == "refs/remotes/origin/child"
