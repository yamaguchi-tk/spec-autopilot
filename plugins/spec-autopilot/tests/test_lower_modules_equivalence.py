"""review_rules.input_kinds・stages.check・watch.tick_one の戻り値・例外・呼び出しを、複雑度を下げる前の実装が返した値（EXPECTED）と突き合わせる。
入力は spec・evidence・host の記録を直に組み、各枝を 1 本ずつ通す。tick_one は report・save・wake・判定の関数を差し替えて、呼び出しの引数と順を記録する。"""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
import review_rules  # noqa: E402
import stages  # noqa: E402
import watch  # noqa: E402

HEAD = "| 入力の種類 | 例 | 期待 | 今の結果 | テスト |"
SEP = "|---|---|---|---|---|"
FAIL_ROW = "| 空 | `x` | 止める | fail | t.py::a |"
PASS_ROW = "| 正 | `y` | 通す | pass | t.py::b |"
TABLE = [HEAD, SEP, FAIL_ROW, PASS_ROW]


def table(*rows, head=HEAD, sep=SEP):
    return "\n".join([head, sep, *rows]) + "\n"


# 名前: inputs/R1.md の中身（None は無い、bytes は書き込む、"dir" は読めない）
INPUT_KINDS = {
    "missing": None,
    "unreadable_directory": "dir",
    "undecodable_bytes": b"\xff\xfe\x00bad",
    "none_line": "- 入力の種類: なし（入力を取らない）\n",
    "none_line_with_blank_tail": "- 入力の種類: なし（入力を取らない）\n\n\n",
    "none_line_with_blank_reason": "- 入力の種類: なし（ ）\n",
    "empty_file": "",
    "only_blank_lines": "\n\n  \n",
    "wrong_header": table(FAIL_ROW, PASS_ROW, head="| 種類 | 例 | 期待 | 今の結果 | テスト |"),
    "header_without_leading_pipe": "入力の種類 | 例 | 期待 | 今の結果 | テスト |\n" + SEP + "\n" + FAIL_ROW + "\n" + PASS_ROW + "\n",
    "header_only": HEAD + "\n",
    "separator_missing": "\n".join([HEAD, FAIL_ROW, PASS_ROW]) + "\n",
    "separator_is_prose": "\n".join([HEAD, "区切り", FAIL_ROW]) + "\n",
    "prose_after_table": "\n".join(TABLE) + "\n補足の文\n",
    "heading_after_table": "\n".join(TABLE) + "\n## 見出し\n",
    "blank_line_inside_table": "\n".join([HEAD, SEP, FAIL_ROW, "", PASS_ROW]) + "\n",
    "second_table": "\n".join([*TABLE, "", HEAD, SEP, FAIL_ROW]) + "\n",
    "separator_row_in_body": "\n".join([*TABLE, SEP]) + "\n",
    "row_without_trailing_pipe": "\n".join([*TABLE, "| 正 | `z` | 通す | pass | t.py::c"]) + "\n",
    "one_data_row": table(FAIL_ROW),
    "no_data_rows": "\n".join([HEAD, SEP]) + "\n",
    "two_rows_without_fail": table(PASS_ROW, "| 正 2 | `z` | 通す | pass | t.py::c |"),
    "fail_and_pass_valid": table(FAIL_ROW, PASS_ROW),
    "trailing_blank_lines_valid": table(FAIL_ROW, PASS_ROW) + "\n\n",
    "four_cells_row": table(FAIL_ROW, "| 正 | `y` | 通す | pass |"),
    "six_cells_row": table(FAIL_ROW, "| 正 | `y` | 通す | pass | t.py::b | 余り |"),
    "empty_cells_row": table(FAIL_ROW, "| | `y` | | pass | t.py::b |"),
    "empty_kind_only": table(FAIL_ROW, "| | `y` | 通す | pass | t.py::b |"),
    "bad_result_row": table(FAIL_ROW, "| 正 | `y` | 通す | ok | t.py::b |"),
    "empty_result_row": table(FAIL_ROW, "| 正 | `y` | 通す | | t.py::b |"),
    "escaped_pipe_in_cell": table("| 縦棒 | `a\\|b` | 止める | fail | t.py::a |", PASS_ROW),
    "unescaped_pipe_makes_six_cells": table("| 縦棒 | `a|b` | 止める | fail | t.py::a |", PASS_ROW),
    "test_cell_backticks_removed": table("| 空 | `x` | 止める | fail | `t.py::a` |", PASS_ROW),
    "several_problems_at_once": table("| a | b | c | maybe | t |", "| | y | | pass |"),
}


def run_input_kinds(tmp_path, name):
    d = tmp_path / "spec"
    (d / "inputs").mkdir(parents=True)
    body = INPUT_KINDS[name]
    f = d / "inputs" / "R1.md"
    if body == "dir":
        f.mkdir()
    elif isinstance(body, bytes):
        f.write_bytes(body)
    elif body is not None:
        f.write_text(body, encoding="utf-8")
    try:
        got = review_rules.input_kinds(d, "R1")
    except Exception as e:
        return ["raises", type(e).__name__]
    return json.loads(json.dumps(got, ensure_ascii=False).replace(json.dumps(str(d))[1:-1], "<D>"))


# --- stages.check ---

LOCAL, DEPLOYED, STAND_IN = stages.LOCAL, stages.DEPLOYED, stages.STAND_IN
TIP = "a" * 40
OLD = "b" * 40
GOOD = f"- commit: {TIP}\n\n$ pytest\n3 passed\n"
GOOD_DEPLOY = "- commit: abcdef1234\n- 結果: Confirmed\n\n$ curl x\nok\n"
APPROVED_AT, EVIDENCE_AT, DEPLOYED_AT = 1000.0, 2000.0, 1500.0
ROUND = {"sha": TIP, "at": 1200.0, "high": []}


def qa_spec(stage_of, reasons=(), with_stage_column=True):
    head = "| 要件 | 段 | 確かめ方 | 合格基準 |\n|---|---|---|---|\n" if with_stage_column else "| 要件 | 確かめ方 | 合格基準 |\n|---|---|---|\n"
    rows = "".join(f"| {r} | {s} | x | y |\n" if with_stage_column else f"| {r} | x | y |\n" for r, s in stage_of.items())
    return f"# t\n\n## 要件\n- R1: a\n\n## QA の方向性\n{head}{rows}\n" + "".join(f"- unverified の承認: {r}（理由）\n" for r in reasons) + "\n## 制約\n- 予算: 60 分\n"


def case(stage_of, rows, evidence=None, reasons=(), parked=(), deployed_at=None, stage="all", merge_sha="abcdef1234ffff", reviews=(ROUND,),
         approved_at=APPROVED_AT, mtime=EVIDENCE_AT, column=True):
    return dict(stage_of=stage_of, rows=rows, evidence=evidence or {}, reasons=reasons, parked=parked, deployed_at=deployed_at, stage=stage,
                merge_sha=merge_sha, reviews=reviews, approved_at=approved_at, mtime=mtime, column=column)


L1, D1 = {"R1": LOCAL}, {"R1": DEPLOYED}
PASS1, UNV1 = {"R1": ("pass", "e")}, {"R1": ("unverified", "e")}
CHECK = {
    "no_stage_column": case(L1, PASS1, column=False),
    "no_rows": case(L1, {}),
    "pr_deployed_pass_is_refused": case(D1, PASS1, stage="pr"),
    "pr_deployed_unverified_without_approval_passes": case(D1, UNV1, stage="pr"),
    "pr_deployed_fail_passes": case(D1, {"R1": ("fail", "e")}, stage="pr"),
    "all_deployed_pass_checks_the_deploy": case(D1, PASS1, stage="all"),
    "unverified_without_approval_or_park": case(L1, UNV1),
    "unverified_with_approval": case(L1, UNV1, reasons=("R1",)),
    "unverified_with_park": case(L1, UNV1, parked=("R1",)),
    "unverified_approval_for_another_requirement": case(L1, UNV1, reasons=("R2",)),
    "fail_row_is_not_checked": case(L1, {"R1": ("fail", "e")}),
    "stand_in_pass_is_not_checked": case({"R1": STAND_IN}, PASS1),
    "pass_for_an_unknown_requirement_is_not_checked": case({}, PASS1),
    "local_without_evidence": case(L1, PASS1),
    "local_empty_evidence": case(L1, PASS1, evidence={"R1": ""}),
    "local_directory_evidence": case(L1, PASS1, evidence={"R1": "dir"}),
    "local_without_command_line": case(L1, PASS1, evidence={"R1": f"- commit: {TIP}\n\n3 passed\n"}),
    "local_command_without_output": case(L1, PASS1, evidence={"R1": f"- commit: {TIP}\n\n3 passed\n$ pytest\n"}),
    "local_commit_is_not_a_round_tip": case(L1, PASS1, evidence={"R1": f"- commit: {OLD}\n\n$ pytest\nok\n"}),
    "local_without_commit_line": case(L1, PASS1, evidence={"R1": "$ pytest\nok\n"}),
    "local_two_commit_lines": case(L1, PASS1, evidence={"R1": f"- commit: {TIP}\n- commit: {TIP}\n\n$ pytest\nok\n"}),
    "local_written_before_approval": case(L1, PASS1, evidence={"R1": GOOD}, mtime=900.0),
    "local_written_before_the_last_high_round": case(L1, PASS1, evidence={"R1": GOOD}, reviews=({**ROUND, "at": 2500.0, "high": ["R1"]},)),
    "local_tip_round_is_before_the_last_high_round": case(L1, PASS1, evidence={"R1": GOOD}, reviews=({**ROUND, "high": ["R1"]}, {"sha": OLD, "at": 1300.0})),
    "local_ok": case(L1, PASS1, evidence={"R1": GOOD}),
    "local_ok_after_the_last_high_round": case(L1, PASS1, evidence={"R1": GOOD}, reviews=({"sha": OLD, "at": 1100.0, "high": ["R1"]}, ROUND)),
    "local_ok_with_a_short_commit": case(L1, PASS1, evidence={"R1": f"- commit: {TIP[:8]}\n\n$ pytest\nok\n"}),
    "local_no_round": case(L1, PASS1, evidence={"R1": GOOD}, reviews=()),
    "deployed_without_a_deploy_record": case(D1, PASS1, evidence={"R1": GOOD_DEPLOY}),
    "deployed_without_evidence": case(D1, PASS1, deployed_at=DEPLOYED_AT),
    "deployed_empty_evidence": case(D1, PASS1, evidence={"R1": ""}, deployed_at=DEPLOYED_AT),
    "deployed_evidence_before_the_deploy": case(D1, PASS1, evidence={"R1": GOOD_DEPLOY}, deployed_at=3000.0),
    "deployed_evidence_at_the_deploy_time": case(D1, PASS1, evidence={"R1": GOOD_DEPLOY}, deployed_at=EVIDENCE_AT),
    "deployed_without_declaration": case(D1, PASS1, evidence={"R1": "$ curl x\nok\n"}, deployed_at=DEPLOYED_AT),
    "deployed_result_not_confirmed": case(D1, PASS1, evidence={"R1": "- commit: abcdef1234\n- 結果: Insufficient\n\n$ curl x\nok\n"}, deployed_at=DEPLOYED_AT),
    "deployed_commit_is_not_the_merge": case(D1, PASS1, evidence={"R1": "- commit: 1234567890\n- 結果: Confirmed\n\n$ curl x\nok\n"}, deployed_at=DEPLOYED_AT),
    "deployed_without_a_merge_sha": case(D1, PASS1, evidence={"R1": GOOD_DEPLOY}, deployed_at=DEPLOYED_AT, merge_sha=None),
    "deployed_without_command_line": case(D1, PASS1, evidence={"R1": "- commit: abcdef1234\n- 結果: Confirmed\n\nok\n"}, deployed_at=DEPLOYED_AT),
    "deployed_ok": case(D1, PASS1, evidence={"R1": GOOD_DEPLOY}, deployed_at=DEPLOYED_AT),
    "several_requirements_keep_the_row_order": case(
        {"R1": LOCAL, "R2": DEPLOYED, "R3": LOCAL, "R4": DEPLOYED},
        {"R1": ("unverified", "e"), "R2": ("pass", "e"), "R3": ("pass", "e"), "R4": ("pass", "e")},
        evidence={"R4": GOOD_DEPLOY}, deployed_at=DEPLOYED_AT, stage="all"),
    "several_requirements_before_the_pr": case(
        {"R1": DEPLOYED, "R2": LOCAL, "R3": DEPLOYED},
        {"R1": ("pass", "e"), "R2": ("unverified", "e"), "R3": ("unverified", "e")}, stage="pr"),
}


def run_check(tmp_path, name):
    c = CHECK[name]
    d = tmp_path / "spec"
    (d / "evidence").mkdir(parents=True)
    (d / "spec.md").write_text(qa_spec(c["stage_of"], c["reasons"], c["column"]), encoding="utf-8")
    for rid, body in c["evidence"].items():
        f = d / "evidence" / f"{rid}.txt"
        if body == "dir":
            f.mkdir()
            continue
        f.write_text(body, encoding="utf-8")
        os.utime(f, (c["mtime"], c["mtime"]))
    try:
        return stages.check(d, c["rows"], set(c["parked"]), c["deployed_at"], c["stage"], c["merge_sha"], list(c["reviews"]), c["approved_at"])
    except Exception as e:
        return ["raises", type(e).__name__]


# --- watch.tick_one ---

SIG = [["spec", "building", "abc"]]
OTHER_SIG = [["spec", "building", "def"]]
LIMITED = '{"is_error": true, "result": "limit"}'


def tick(rec="ok", specs=("spec",), specs_quiet=True, reasons=("why",), awaiting=False, others=False, alive=False, quiet=True, w0=None,
         log=None, wake_error=False):
    return dict(rec=rec, specs=specs, specs_quiet=specs_quiet, reasons=list(reasons), awaiting=awaiting, others=others, alive=alive,
                quiet=quiet, w0=w0, log=log, wake_error=wake_error)


STUCK = {"sig": SIG, "n": 0}
TICK = {
    "no_specs_returns_before_reading_anything_else": tick(specs=()),
    "no_record_and_specs_not_quiet": tick(rec=None, specs_quiet=False),
    "no_record_and_no_reason": tick(rec=None, reasons=()),
    "no_record_and_awaiting": tick(rec=None, awaiting=True),
    "no_record_and_awaiting_on_the_second_spec": tick(rec=None, specs=("spec", "spec2"), awaiting=True),
    "no_record_and_another_session_alive": tick(rec=None, others=True),
    "no_record_reports": tick(rec=None),
    "no_record_reports_with_a_saved_watch_file": tick(rec=None, w0={"reported": "x", "n": 2}),
    "empty_record_is_a_missing_record": tick(rec={}),
    "living_but_not_silent": tick(alive=True, quiet=False),
    "dead_but_not_quiet": tick(alive=False, quiet=False),
    "no_reason_to_wake": tick(reasons=()),
    "awaiting_a_machine_wait": tick(awaiting=True),
    "another_session_alive": tick(others=True),
    "living_reports_instead_of_waking": tick(alive=True),
    "living_reports_and_keeps_the_saved_watch_file": tick(alive=True, w0={"reported": "x", "sig": OTHER_SIG, "n": 2}),
    "signature_changed_resets_the_count": tick(w0={"sig": OTHER_SIG, "n": 2}),
    "no_watch_file_starts_from_zero": tick(),
    "same_signature_and_a_limited_log_gives_back_one_wake": tick(w0={"sig": SIG, "n": 2, "log": "LOG"}, log=LIMITED),
    "same_signature_and_a_limited_log_does_not_go_below_zero": tick(w0={"sig": SIG, "n": 0, "log": "LOG"}, log=LIMITED),
    "same_signature_and_an_unlimited_log_keeps_the_count": tick(w0={"sig": SIG, "n": 2, "log": "LOG"}, log='{"is_error": false}'),
    "same_signature_and_a_missing_log_keeps_the_count": tick(w0={"sig": SIG, "n": 2, "log": "LOG"}),
    "same_signature_without_a_log_keeps_the_count": tick(w0={"sig": SIG, "n": 2}),
    "mode_not_allowed": tick(rec="mode:default", w0=STUCK),
    "mode_missing": tick(rec="mode:none", w0=STUCK),
    "mode_not_allowed_wins_over_the_wake_limit": tick(rec="mode:default", w0={"sig": SIG, "n": 3}),
    "wake_limit_reached": tick(w0={"sig": SIG, "n": 3}),
    "wake_limit_reached_wins_over_a_missing_cwd": tick(rec="cwd:missing", w0={"sig": SIG, "n": 3}),
    "wake_limit_reached_after_a_limited_log_gives_one_back": tick(w0={"sig": SIG, "n": 3, "log": "LOG"}, log=LIMITED),
    "one_below_the_wake_limit_wakes": tick(w0={"sig": SIG, "n": 2}),
    "cwd_is_not_a_directory": tick(rec="cwd:missing", w0=STUCK),
    "cwd_is_not_a_string": tick(rec="cwd:number", w0=STUCK),
    "cwd_is_absent": tick(rec="cwd:absent", w0=STUCK),
    "wake": tick(),
    "wake_with_a_bad_count_in_the_file": tick(w0={"sig": SIG, "n": "1"}),
    "wake_fails_to_start": tick(wake_error=True),
}


def run_tick(tmp_path, monkeypatch, name):
    c = TICK[name]
    home = tmp_path / "home"
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    dirs = [tmp_path / s for s in c["specs"]]
    for d in dirs:
        d.mkdir(exist_ok=True)
    session = "s1"
    hf = home / "sessions" / f"{session}.host.json"
    hf.parent.mkdir(parents=True)
    rec = c["rec"]
    if rec is not None:
        base = {"pid": 4242, "started": 12.5, "mode": "auto", "cwd": str(repo_dir), "transcript": "t.jsonl", "at": 1.0}
        if rec == "ok" or rec == {}:
            base = base if rec == "ok" else {}
        elif rec.startswith("mode:"):
            base["mode"] = None if rec == "mode:none" else rec[5:]
        elif rec == "cwd:missing":
            base["cwd"] = str(tmp_path / "gone")
        elif rec == "cwd:number":
            base["cwd"] = 5
        elif rec == "cwd:absent":
            del base["cwd"]
        hf.write_text(json.dumps(base), encoding="utf-8")
    wf = home / "watch" / f"{session}.json"
    log_file = tmp_path / "limited.log"
    if c["w0"] is not None:
        wf.parent.mkdir(parents=True)
        wf.write_text(json.dumps(c["w0"]).replace('"LOG"', json.dumps(str(log_file))), encoding="utf-8")
    if c["log"] is not None:
        log_file.write_text(c["log"], encoding="utf-8")
    calls = []

    def fake_save(f, data):
        calls.append(["save", str(f), copy.deepcopy(data)])

    def fake_report(ap, s, specs, why, w):
        calls.append(["report", s, [str(x) for x in specs], why, copy.deepcopy(w)])
        w["reported"] = why

    def fake_wake(s, r, w):
        calls.append(["wake", s, copy.deepcopy(r), copy.deepcopy(w)])
        if c["wake_error"]:
            raise OSError("no claude")
        w["log"] = "LOGFILE"

    monkeypatch.setattr(watch, "home", lambda: home)
    monkeypatch.setattr(watch, "host_file", lambda s: hf)
    monkeypatch.setattr(watch, "recorded_specs", lambda s: dirs)
    monkeypatch.setattr(watch, "save", fake_save)
    monkeypatch.setattr(watch, "report", fake_report)
    monkeypatch.setattr(watch, "wake", fake_wake)
    monkeypatch.setattr(watch, "specs_quiet", lambda specs, sec: calls.append(["specs_quiet", sec]) or c["specs_quiet"])
    monkeypatch.setattr(watch, "reasons", lambda ap, s: calls.append(["reasons", s]) or c["reasons"])
    monkeypatch.setattr(watch, "awaiting", lambda dep, d: calls.append(["awaiting", d.name]) or c["awaiting"])
    monkeypatch.setattr(watch, "others_alive", lambda ap, s, specs: calls.append(["others_alive", s]) or c["others"])
    monkeypatch.setattr(watch, "alive", lambda pid, started: calls.append(["alive", pid, started]) or c["alive"])
    monkeypatch.setattr(watch, "quiet", lambda r, sec=watch.QUIET_SEC: calls.append(["quiet", sec]) or c["quiet"])
    monkeypatch.setattr(watch, "signature", lambda ap, specs: calls.append(["signature"]) or copy.deepcopy(SIG))
    try:
        returned = watch.tick_one(object(), object(), session)
    except Exception as e:
        returned = ["raises", type(e).__name__]
    out = json.dumps([returned, calls], ensure_ascii=False).replace(json.dumps(str(tmp_path))[1:-1], "<T>")
    return json.loads(out)


EXPECTED = {'input_kinds': {'missing': [[], ['<D>/inputs/R1.md が無い。`| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` の表を書く'], False],
                 'unreadable_directory': [[], ['<D>/inputs/R1.md が読めない（IsADirectoryError）'], False],
                 'undecodable_bytes': [[], ['<D>/inputs/R1.md が読めない（UnicodeDecodeError）'], False],
                 'none_line': [[], [], True],
                 'none_line_with_blank_tail': [[], [], True],
                 'none_line_with_blank_reason': [[],
                                                 ['<D>/inputs/R1.md の表が読めない（1 行目が見出し `| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` でない）: 1 行目: - 入力の種類: なし（ ）'],
                                                 False],
                 'empty_file': [[], ['<D>/inputs/R1.md に見出し `| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` の表が無い'], False],
                 'only_blank_lines': [[], ['<D>/inputs/R1.md に見出し `| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` の表が無い'], False],
                 'wrong_header': [[],
                                  ['<D>/inputs/R1.md の表が読めない（1 行目が見出し `| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` でない）: 1 行目: | 種類 | 例 | 期待 | 今の結果 | テスト |'],
                                  False],
                 'header_without_leading_pipe': [[],
                                                 ['<D>/inputs/R1.md の表が読めない（1 行目が見出し `| 入力の種類 | 例 | 期待 | 今の結果 | テスト |` でない）: 1 行目: 入力の種類 | 例 | 期待 | '
                                                  '今の結果 | テスト |'],
                                                 False],
                 'header_only': [[], ['<D>/inputs/R1.md の表が読めない（2 行目が区切りの行でない）: 1 行目: | 入力の種類 | 例 | 期待 | 今の結果 | テスト |'], False],
                 'separator_missing': [[], ['<D>/inputs/R1.md の表が読めない（2 行目が区切りの行でない）: 2 行目: | 空 | `x` | 止める | fail | t.py::a |'], False],
                 'separator_is_prose': [[], ['<D>/inputs/R1.md の表が読めない（2 行目が区切りの行でない）: 2 行目: 区切り'], False],
                 'prose_after_table': [[], ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 5 行目: 補足の文'], False],
                 'heading_after_table': [[], ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 5 行目: ## 見出し'], False],
                 'blank_line_inside_table': [[], ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 4 行目: （空行）'], False],
                 'second_table': [[],
                                  ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 5 行目: （空行）',
                                   '<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 6 行目: | 入力の種類 | 例 | 期待 | 今の結果 | テスト |',
                                   '<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 7 行目: |---|---|---|---|---|'],
                                  False],
                 'separator_row_in_body': [[],
                                           ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 5 行目: |---|---|---|---|---|'],
                                           False],
                 'row_without_trailing_pipe': [[],
                                               ['<D>/inputs/R1.md の表が読めない（表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く）: 5 行目: | 正 | `z` | 通す | '
                                                'pass | t.py::c'],
                                               False],
                 'one_data_row': [[{'入力の種類': '空',
                                    '例': '`x`',
                                    '期待': '止める',
                                    '今の結果': 'fail',
                                    'テスト': 't.py::a',
                                    'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                    'n': 5}],
                                  ['<D>/inputs/R1.md のデータの行が 1 行しかない（2 行以上、落ちた入力と同じ処理を通るほかの種類を書く）'],
                                  False],
                 'no_data_rows': [[], ['<D>/inputs/R1.md のデータの行が 0 行しかない（2 行以上、落ちた入力と同じ処理を通るほかの種類を書く）'], False],
                 'two_rows_without_fail': [[{'入力の種類': '正',
                                             '例': '`y`',
                                             '期待': '通す',
                                             '今の結果': 'pass',
                                             'テスト': 't.py::b',
                                             'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                             'n': 5},
                                            {'入力の種類': '正 2',
                                             '例': '`z`',
                                             '期待': '通す',
                                             '今の結果': 'pass',
                                             'テスト': 't.py::c',
                                             'raw': '| 正 2 | `z` | 通す | pass | t.py::c |',
                                             'n': 5}],
                                           ['<D>/inputs/R1.md に今の結果が fail の行が 1 つも無い（落ちた入力の行は fail で書く）'],
                                           False],
                 'fail_and_pass_valid': [[{'入力の種類': '空',
                                           '例': '`x`',
                                           '期待': '止める',
                                           '今の結果': 'fail',
                                           'テスト': 't.py::a',
                                           'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                           'n': 5},
                                          {'入力の種類': '正',
                                           '例': '`y`',
                                           '期待': '通す',
                                           '今の結果': 'pass',
                                           'テスト': 't.py::b',
                                           'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                           'n': 5}],
                                         [],
                                         False],
                 'trailing_blank_lines_valid': [[{'入力の種類': '空',
                                                  '例': '`x`',
                                                  '期待': '止める',
                                                  '今の結果': 'fail',
                                                  'テスト': 't.py::a',
                                                  'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                                  'n': 5},
                                                 {'入力の種類': '正',
                                                  '例': '`y`',
                                                  '期待': '通す',
                                                  '今の結果': 'pass',
                                                  'テスト': 't.py::b',
                                                  'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                                  'n': 5}],
                                                [],
                                                False],
                 'four_cells_row': [[{'入力の種類': '空',
                                      '例': '`x`',
                                      '期待': '止める',
                                      '今の結果': 'fail',
                                      'テスト': 't.py::a',
                                      'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                      'n': 5},
                                     {'入力の種類': '正', '例': '`y`', '期待': '通す', '今の結果': 'pass', 'テスト': '', 'raw': '| 正 | `y` | 通す | pass |', 'n': 4}],
                                    ['<D>/inputs/R1.md の行の欄が 5 つでない: | 正 | `y` | 通す | pass |'],
                                    False],
                 'six_cells_row': [[{'入力の種類': '空',
                                     '例': '`x`',
                                     '期待': '止める',
                                     '今の結果': 'fail',
                                     'テスト': 't.py::a',
                                     'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                     'n': 5},
                                    {'入力の種類': '正',
                                     '例': '`y`',
                                     '期待': '通す',
                                     '今の結果': 'pass',
                                     'テスト': 't.py::b',
                                     'raw': '| 正 | `y` | 通す | pass | t.py::b | 余り |',
                                     'n': 6}],
                                   ['<D>/inputs/R1.md の行の欄が 5 つでない: | 正 | `y` | 通す | pass | t.py::b | 余り |'],
                                   False],
                 'empty_cells_row': [[{'入力の種類': '空',
                                       '例': '`x`',
                                       '期待': '止める',
                                       '今の結果': 'fail',
                                       'テスト': 't.py::a',
                                       'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                       'n': 5},
                                      {'入力の種類': '',
                                       '例': '`y`',
                                       '期待': '',
                                       '今の結果': 'pass',
                                       'テスト': 't.py::b',
                                       'raw': '| | `y` | | pass | t.py::b |',
                                       'n': 5}],
                                     ['<D>/inputs/R1.md の 入力の種類・期待 が空の行: | | `y` | | pass | t.py::b |'],
                                     False],
                 'empty_kind_only': [[{'入力の種類': '空',
                                       '例': '`x`',
                                       '期待': '止める',
                                       '今の結果': 'fail',
                                       'テスト': 't.py::a',
                                       'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                       'n': 5},
                                      {'入力の種類': '',
                                       '例': '`y`',
                                       '期待': '通す',
                                       '今の結果': 'pass',
                                       'テスト': 't.py::b',
                                       'raw': '| | `y` | 通す | pass | t.py::b |',
                                       'n': 5}],
                                     ['<D>/inputs/R1.md の 入力の種類 が空の行: | | `y` | 通す | pass | t.py::b |'],
                                     False],
                 'bad_result_row': [[{'入力の種類': '空',
                                      '例': '`x`',
                                      '期待': '止める',
                                      '今の結果': 'fail',
                                      'テスト': 't.py::a',
                                      'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                      'n': 5},
                                     {'入力の種類': '正',
                                      '例': '`y`',
                                      '期待': '通す',
                                      '今の結果': 'ok',
                                      'テスト': 't.py::b',
                                      'raw': '| 正 | `y` | 通す | ok | t.py::b |',
                                      'n': 5}],
                                    ['<D>/inputs/R1.md の今の結果が pass・fail でない行: | 正 | `y` | 通す | ok | t.py::b |'],
                                    False],
                 'empty_result_row': [[{'入力の種類': '空',
                                        '例': '`x`',
                                        '期待': '止める',
                                        '今の結果': 'fail',
                                        'テスト': 't.py::a',
                                        'raw': '| 空 | `x` | 止める | fail | t.py::a |',
                                        'n': 5},
                                       {'入力の種類': '正',
                                        '例': '`y`',
                                        '期待': '通す',
                                        '今の結果': '',
                                        'テスト': 't.py::b',
                                        'raw': '| 正 | `y` | 通す | | t.py::b |',
                                        'n': 5}],
                                      ['<D>/inputs/R1.md の今の結果が pass・fail でない行: | 正 | `y` | 通す | | t.py::b |'],
                                      False],
                 'escaped_pipe_in_cell': [[{'入力の種類': '縦棒',
                                            '例': '`a\\|b`',
                                            '期待': '止める',
                                            '今の結果': 'fail',
                                            'テスト': 't.py::a',
                                            'raw': '| 縦棒 | `a\\|b` | 止める | fail | t.py::a |',
                                            'n': 5},
                                           {'入力の種類': '正',
                                            '例': '`y`',
                                            '期待': '通す',
                                            '今の結果': 'pass',
                                            'テスト': 't.py::b',
                                            'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                            'n': 5}],
                                          [],
                                          False],
                 'unescaped_pipe_makes_six_cells': [[{'入力の種類': '縦棒',
                                                      '例': '`a',
                                                      '期待': 'b`',
                                                      '今の結果': '止める',
                                                      'テスト': 'fail',
                                                      'raw': '| 縦棒 | `a|b` | 止める | fail | t.py::a |',
                                                      'n': 6},
                                                     {'入力の種類': '正',
                                                      '例': '`y`',
                                                      '期待': '通す',
                                                      '今の結果': 'pass',
                                                      'テスト': 't.py::b',
                                                      'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                                      'n': 5}],
                                                    ['<D>/inputs/R1.md の行の欄が 5 つでない: | 縦棒 | `a|b` | 止める | fail | t.py::a |',
                                                     '<D>/inputs/R1.md に今の結果が fail の行が 1 つも無い（落ちた入力の行は fail で書く）'],
                                                    False],
                 'test_cell_backticks_removed': [[{'入力の種類': '空',
                                                   '例': '`x`',
                                                   '期待': '止める',
                                                   '今の結果': 'fail',
                                                   'テスト': 't.py::a',
                                                   'raw': '| 空 | `x` | 止める | fail | `t.py::a` |',
                                                   'n': 5},
                                                  {'入力の種類': '正',
                                                   '例': '`y`',
                                                   '期待': '通す',
                                                   '今の結果': 'pass',
                                                   'テスト': 't.py::b',
                                                   'raw': '| 正 | `y` | 通す | pass | t.py::b |',
                                                   'n': 5}],
                                                 [],
                                                 False],
                 'several_problems_at_once': [[{'入力の種類': 'a',
                                                '例': 'b',
                                                '期待': 'c',
                                                '今の結果': 'maybe',
                                                'テスト': 't',
                                                'raw': '| a | b | c | maybe | t |',
                                                'n': 5},
                                               {'入力の種類': '', '例': 'y', '期待': '', '今の結果': 'pass', 'テスト': '', 'raw': '| | y | | pass |', 'n': 4}],
                                              ['<D>/inputs/R1.md の今の結果が pass・fail でない行: | a | b | c | maybe | t |',
                                               '<D>/inputs/R1.md の行の欄が 5 つでない: | | y | | pass |',
                                               '<D>/inputs/R1.md に今の結果が fail の行が 1 つも無い（落ちた入力の行は fail で書く）'],
                                              False]},
 'check': {'no_stage_column': [],
           'no_rows': [],
           'pr_deployed_pass_is_refused': ['R1 は段がデプロイ後なので、PR の前は pass にしない（`unverified（デプロイ後に確かめる）`）'],
           'pr_deployed_unverified_without_approval_passes': [],
           'pr_deployed_fail_passes': [],
           'all_deployed_pass_checks_the_deploy': ['R1 は段がデプロイ後なのに、最後のマージの commit のデプロイを確かめた記録が無い（pass にできない）'],
           'unverified_without_approval_or_park': ['R1 は unverified だが、spec の `- unverified の承認: R1（<理由>）` も、その要件を積んだ park も無い（本物で確かめるか、積む）'],
           'unverified_with_approval': [],
           'unverified_with_park': [],
           'unverified_approval_for_another_requirement': ['R1 は unverified だが、spec の `- unverified の承認: R1（<理由>）` も、その要件を積んだ park も無い（本物で確かめるか、積む）'],
           'fail_row_is_not_checked': [],
           'stand_in_pass_is_not_checked': [],
           'pass_for_an_unknown_requirement_is_not_checked': [],
           'local_without_evidence': ['R1 は段が手元で実物なので、実行の出力を spec/evidence/R1.txt に残す（空でないファイル）'],
           'local_empty_evidence': ['R1 は段が手元で実物なので、実行の出力を spec/evidence/R1.txt に残す（空でないファイル）'],
           'local_directory_evidence': ['R1 は段が手元で実物なので、実行の出力を spec/evidence/R1.txt に残す（空でないファイル）'],
           'local_without_command_line': ['R1 の spec/evidence/R1.txt に、実行したコマンドの行（`$ <コマンド>`）とその出力が無い'],
           'local_command_without_output': ['R1 の spec/evidence/R1.txt に、実行したコマンドの行（`$ <コマンド>`）とその出力が無い'],
           'local_commit_is_not_a_round_tip': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail の巡の出力。確かめ直して、渡された tip '
                                               'を頭に書いて書き直す）'],
           'local_without_commit_line': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail の巡の出力。確かめ直して、渡された tip '
                                         'を頭に書いて書き直す）'],
           'local_two_commit_lines': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail の巡の出力。確かめ直して、渡された tip '
                                      'を頭に書いて書き直す）'],
           'local_written_before_approval': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail の巡の出力。確かめ直して、渡された tip '
                                             'を頭に書いて書き直す）'],
           'local_written_before_the_last_high_round': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail '
                                                        'の巡の出力。確かめ直して、渡された tip を頭に書いて書き直す）'],
           'local_tip_round_is_before_the_last_high_round': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail '
                                                             'の巡の出力。確かめ直して、渡された tip を頭に書いて書き直す）'],
           'local_ok': [],
           'local_ok_after_the_last_high_round': [],
           'local_ok_with_a_short_commit': [],
           'local_no_round': ['R1 の evidence/R1.txt の頭の `- commit:` が、R1 を最後に確かめた評価役の巡の tip でない（前の承認か fail の巡の出力。確かめ直して、渡された tip を頭に書いて書き直す）'],
           'deployed_without_a_deploy_record': ['R1 は段がデプロイ後なのに、最後のマージの commit のデプロイを確かめた記録が無い（pass にできない）'],
           'deployed_without_evidence': ['R1 は段がデプロイ後なので、実環境の出力を spec/evidence/R1.txt に残す（空でないファイル）'],
           'deployed_empty_evidence': ['R1 は段がデプロイ後なので、実環境の出力を spec/evidence/R1.txt に残す（空でないファイル）'],
           'deployed_evidence_before_the_deploy': ['R1 の evidence/R1.txt がデプロイの前のもの。デプロイの後に実環境で確かめ直して書き直す'],
           'deployed_evidence_at_the_deploy_time': ['R1 の evidence/R1.txt がデプロイの前のもの。デプロイの後に実環境で確かめ直して書き直す'],
           'deployed_without_declaration': ['R1 の evidence/R1.txt の頭に `- commit: <最後のマージの sha>` と `- 結果: Confirmed` が 1 本ずつ無い（Insufficient は '
                                            'fail、Inconclusive は unverified にする）'],
           'deployed_result_not_confirmed': ['R1 の evidence/R1.txt の頭に `- commit: <最後のマージの sha>` と `- 結果: Confirmed` が 1 本ずつ無い（Insufficient は '
                                             'fail、Inconclusive は unverified にする）'],
           'deployed_commit_is_not_the_merge': ['R1 の evidence/R1.txt の頭に `- commit: <最後のマージの sha>` と `- 結果: Confirmed` が 1 本ずつ無い（Insufficient は '
                                                'fail、Inconclusive は unverified にする）'],
           'deployed_without_a_merge_sha': ['R1 の evidence/R1.txt の頭に `- commit: <最後のマージの sha>` と `- 結果: Confirmed` が 1 本ずつ無い（Insufficient は '
                                            'fail、Inconclusive は unverified にする）'],
           'deployed_without_command_line': ['R1 の evidence/R1.txt に、実行したコマンドの行（`$ <コマンド>`）とその出力が無い'],
           'deployed_ok': [],
           'several_requirements_keep_the_row_order': ['R1 は unverified だが、spec の `- unverified の承認: R1（<理由>）` も、その要件を積んだ park も無い（本物で確かめるか、積む）',
                                                       'R2 は段がデプロイ後なので、実環境の出力を spec/evidence/R2.txt に残す（空でないファイル）',
                                                       'R3 は段が手元で実物なので、実行の出力を spec/evidence/R3.txt に残す（空でないファイル）'],
           'several_requirements_before_the_pr': ['R1 は段がデプロイ後なので、PR の前は pass にしない（`unverified（デプロイ後に確かめる）`）',
                                                  'R2 は unverified だが、spec の `- unverified の承認: R2（<理由>）` も、その要件を積んだ park も無い（本物で確かめるか、積む）']},
 'tick_one': {'no_specs_returns_before_reading_anything_else': [None, []],
              'no_record_and_specs_not_quiet': [None, [['specs_quiet', 1800]]],
              'no_record_and_no_reason': [None, [['specs_quiet', 1800], ['reasons', 's1']]],
              'no_record_and_awaiting': [None, [['specs_quiet', 1800], ['reasons', 's1'], ['awaiting', 'spec']]],
              'no_record_and_awaiting_on_the_second_spec': [None, [['specs_quiet', 1800], ['reasons', 's1'], ['awaiting', 'spec']]],
              'no_record_and_another_session_alive': [None, [['specs_quiet', 1800], ['reasons', 's1'], ['awaiting', 'spec'], ['others_alive', 's1']]],
              'no_record_reports': [None,
                                    [['specs_quiet', 1800],
                                     ['reasons', 's1'],
                                     ['awaiting', 'spec'],
                                     ['others_alive', 's1'],
                                     ['report', 's1', ['<T>/spec'], 'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける', {}],
                                     ['save', '<T>/home/watch/s1.json', {'reported': 'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける'}]]],
              'no_record_reports_with_a_saved_watch_file': [None,
                                                            [['specs_quiet', 1800],
                                                             ['reasons', 's1'],
                                                             ['awaiting', 'spec'],
                                                             ['others_alive', 's1'],
                                                             ['report',
                                                              's1',
                                                              ['<T>/spec'],
                                                              'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける',
                                                              {'reported': 'x', 'n': 2}],
                                                             ['save',
                                                              '<T>/home/watch/s1.json',
                                                              {'reported': 'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける', 'n': 2}]]],
              'empty_record_is_a_missing_record': [None,
                                                   [['specs_quiet', 1800],
                                                    ['reasons', 's1'],
                                                    ['awaiting', 'spec'],
                                                    ['others_alive', 's1'],
                                                    ['report', 's1', ['<T>/spec'], 'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける', {}],
                                                    ['save',
                                                     '<T>/home/watch/s1.json',
                                                     {'reported': 'host の記録が無いので起こせない。spec が 30 分動いていない。止まっていればセッションを開いて続ける'}]]],
              'living_but_not_silent': [None, [['alive', 4242, 12.5], ['quiet', 1800]]],
              'dead_but_not_quiet': [None, [['alive', 4242, 12.5], ['quiet', 600]]],
              'no_reason_to_wake': [None, [['alive', 4242, 12.5], ['quiet', 600], ['reasons', 's1']]],
              'awaiting_a_machine_wait': [None, [['alive', 4242, 12.5], ['quiet', 600], ['reasons', 's1'], ['awaiting', 'spec']]],
              'another_session_alive': [None,
                                        [['alive', 4242, 12.5], ['quiet', 600], ['reasons', 's1'], ['awaiting', 'spec'], ['others_alive', 's1']]],
              'living_reports_instead_of_waking': [None,
                                                   [['alive', 4242, 12.5],
                                                    ['quiet', 1800],
                                                    ['reasons', 's1'],
                                                    ['awaiting', 'spec'],
                                                    ['others_alive', 's1'],
                                                    ['report', 's1', ['<T>/spec'], 'セッションは開いているが 30 分動いていない（利用の上限など）。セッションを開いて続ける', {}],
                                                    ['save',
                                                     '<T>/home/watch/s1.json',
                                                     {'reported': 'セッションは開いているが 30 分動いていない（利用の上限など）。セッションを開いて続ける'}]]],
              'living_reports_and_keeps_the_saved_watch_file': [None,
                                                                [['alive', 4242, 12.5],
                                                                 ['quiet', 1800],
                                                                 ['reasons', 's1'],
                                                                 ['awaiting', 'spec'],
                                                                 ['others_alive', 's1'],
                                                                 ['report',
                                                                  's1',
                                                                  ['<T>/spec'],
                                                                  'セッションは開いているが 30 分動いていない（利用の上限など）。セッションを開いて続ける',
                                                                  {'reported': 'x', 'sig': [['spec', 'building', 'def']], 'n': 2}],
                                                                 ['save',
                                                                  '<T>/home/watch/s1.json',
                                                                  {'reported': 'セッションは開いているが 30 分動いていない（利用の上限など）。セッションを開いて続ける',
                                                                   'sig': [['spec', 'building', 'def']],
                                                                   'n': 2}]]],
              'signature_changed_resets_the_count': [None,
                                                     [['alive', 4242, 12.5],
                                                      ['quiet', 600],
                                                      ['reasons', 's1'],
                                                      ['awaiting', 'spec'],
                                                      ['others_alive', 's1'],
                                                      ['signature'],
                                                      ['wake',
                                                       's1',
                                                       {'pid': 4242,
                                                        'started': 12.5,
                                                        'mode': 'auto',
                                                        'cwd': '<T>/repo',
                                                        'transcript': 't.jsonl',
                                                        'at': 1.0},
                                                       {'sig': [['spec', 'building', 'abc']], 'n': 1}],
                                                      ['save',
                                                       '<T>/home/watch/s1.json',
                                                       {'sig': [['spec', 'building', 'abc']], 'n': 1, 'log': 'LOGFILE'}]]],
              'no_watch_file_starts_from_zero': [None,
                                                 [['alive', 4242, 12.5],
                                                  ['quiet', 600],
                                                  ['reasons', 's1'],
                                                  ['awaiting', 'spec'],
                                                  ['others_alive', 's1'],
                                                  ['signature'],
                                                  ['wake',
                                                   's1',
                                                   {'pid': 4242,
                                                    'started': 12.5,
                                                    'mode': 'auto',
                                                    'cwd': '<T>/repo',
                                                    'transcript': 't.jsonl',
                                                    'at': 1.0},
                                                   {'sig': [['spec', 'building', 'abc']], 'n': 1}],
                                                  ['save',
                                                   '<T>/home/watch/s1.json',
                                                   {'sig': [['spec', 'building', 'abc']], 'n': 1, 'log': 'LOGFILE'}]]],
              'same_signature_and_a_limited_log_gives_back_one_wake': [None,
                                                                       [['alive', 4242, 12.5],
                                                                        ['quiet', 600],
                                                                        ['reasons', 's1'],
                                                                        ['awaiting', 'spec'],
                                                                        ['others_alive', 's1'],
                                                                        ['signature'],
                                                                        ['wake',
                                                                         's1',
                                                                         {'pid': 4242,
                                                                          'started': 12.5,
                                                                          'mode': 'auto',
                                                                          'cwd': '<T>/repo',
                                                                          'transcript': 't.jsonl',
                                                                          'at': 1.0},
                                                                         {'sig': [['spec', 'building', 'abc']], 'n': 2, 'log': '<T>/limited.log'}],
                                                                        ['save',
                                                                         '<T>/home/watch/s1.json',
                                                                         {'sig': [['spec', 'building', 'abc']], 'n': 2, 'log': 'LOGFILE'}]]],
              'same_signature_and_a_limited_log_does_not_go_below_zero': [None,
                                                                          [['alive', 4242, 12.5],
                                                                           ['quiet', 600],
                                                                           ['reasons', 's1'],
                                                                           ['awaiting', 'spec'],
                                                                           ['others_alive', 's1'],
                                                                           ['signature'],
                                                                           ['wake',
                                                                            's1',
                                                                            {'pid': 4242,
                                                                             'started': 12.5,
                                                                             'mode': 'auto',
                                                                             'cwd': '<T>/repo',
                                                                             'transcript': 't.jsonl',
                                                                             'at': 1.0},
                                                                            {'sig': [['spec', 'building', 'abc']], 'n': 1, 'log': '<T>/limited.log'}],
                                                                           ['save',
                                                                            '<T>/home/watch/s1.json',
                                                                            {'sig': [['spec', 'building', 'abc']], 'n': 1, 'log': 'LOGFILE'}]]],
              'same_signature_and_an_unlimited_log_keeps_the_count': [None,
                                                                      [['alive', 4242, 12.5],
                                                                       ['quiet', 600],
                                                                       ['reasons', 's1'],
                                                                       ['awaiting', 'spec'],
                                                                       ['others_alive', 's1'],
                                                                       ['signature'],
                                                                       ['wake',
                                                                        's1',
                                                                        {'pid': 4242,
                                                                         'started': 12.5,
                                                                         'mode': 'auto',
                                                                         'cwd': '<T>/repo',
                                                                         'transcript': 't.jsonl',
                                                                         'at': 1.0},
                                                                        {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': '<T>/limited.log'}],
                                                                       ['save',
                                                                        '<T>/home/watch/s1.json',
                                                                        {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': 'LOGFILE'}]]],
              'same_signature_and_a_missing_log_keeps_the_count': [None,
                                                                   [['alive', 4242, 12.5],
                                                                    ['quiet', 600],
                                                                    ['reasons', 's1'],
                                                                    ['awaiting', 'spec'],
                                                                    ['others_alive', 's1'],
                                                                    ['signature'],
                                                                    ['wake',
                                                                     's1',
                                                                     {'pid': 4242,
                                                                      'started': 12.5,
                                                                      'mode': 'auto',
                                                                      'cwd': '<T>/repo',
                                                                      'transcript': 't.jsonl',
                                                                      'at': 1.0},
                                                                     {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': '<T>/limited.log'}],
                                                                    ['save',
                                                                     '<T>/home/watch/s1.json',
                                                                     {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': 'LOGFILE'}]]],
              'same_signature_without_a_log_keeps_the_count': [None,
                                                               [['alive', 4242, 12.5],
                                                                ['quiet', 600],
                                                                ['reasons', 's1'],
                                                                ['awaiting', 'spec'],
                                                                ['others_alive', 's1'],
                                                                ['signature'],
                                                                ['wake',
                                                                 's1',
                                                                 {'pid': 4242,
                                                                  'started': 12.5,
                                                                  'mode': 'auto',
                                                                  'cwd': '<T>/repo',
                                                                  'transcript': 't.jsonl',
                                                                  'at': 1.0},
                                                                 {'sig': [['spec', 'building', 'abc']], 'n': 3}],
                                                                ['save',
                                                                 '<T>/home/watch/s1.json',
                                                                 {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': 'LOGFILE'}]]],
              'mode_not_allowed': [None,
                                   [['alive', 4242, 12.5],
                                    ['quiet', 600],
                                    ['reasons', 's1'],
                                    ['awaiting', 'spec'],
                                    ['others_alive', 's1'],
                                    ['signature'],
                                    ['report',
                                     's1',
                                     ['<T>/spec'],
                                     '権限の mode（default）では headless で起こせない。セッションを開いて続ける',
                                     {'sig': [['spec', 'building', 'abc']], 'n': 0}],
                                    ['save',
                                     '<T>/home/watch/s1.json',
                                     {'sig': [['spec', 'building', 'abc']],
                                      'n': 0,
                                      'reported': '権限の mode（default）では headless で起こせない。セッションを開いて続ける'}]]],
              'mode_missing': [None,
                               [['alive', 4242, 12.5],
                                ['quiet', 600],
                                ['reasons', 's1'],
                                ['awaiting', 'spec'],
                                ['others_alive', 's1'],
                                ['signature'],
                                ['report',
                                 's1',
                                 ['<T>/spec'],
                                 '権限の mode（None）では headless で起こせない。セッションを開いて続ける',
                                 {'sig': [['spec', 'building', 'abc']], 'n': 0}],
                                ['save',
                                 '<T>/home/watch/s1.json',
                                 {'sig': [['spec', 'building', 'abc']], 'n': 0, 'reported': '権限の mode（None）では headless で起こせない。セッションを開いて続ける'}]]],
              'mode_not_allowed_wins_over_the_wake_limit': [None,
                                                            [['alive', 4242, 12.5],
                                                             ['quiet', 600],
                                                             ['reasons', 's1'],
                                                             ['awaiting', 'spec'],
                                                             ['others_alive', 's1'],
                                                             ['signature'],
                                                             ['report',
                                                              's1',
                                                              ['<T>/spec'],
                                                              '権限の mode（default）では headless で起こせない。セッションを開いて続ける',
                                                              {'sig': [['spec', 'building', 'abc']], 'n': 3}],
                                                             ['save',
                                                              '<T>/home/watch/s1.json',
                                                              {'sig': [['spec', 'building', 'abc']],
                                                               'n': 3,
                                                               'reported': '権限の mode（default）では headless で起こせない。セッションを開いて続ける'}]]],
              'wake_limit_reached': [None,
                                     [['alive', 4242, 12.5],
                                      ['quiet', 600],
                                      ['reasons', 's1'],
                                      ['awaiting', 'spec'],
                                      ['others_alive', 's1'],
                                      ['signature'],
                                      ['report',
                                       's1',
                                       ['<T>/spec'],
                                       '止まったセッションを 3 回起こしたが進まない。セッションを開いて確かめる',
                                       {'sig': [['spec', 'building', 'abc']], 'n': 3}],
                                      ['save',
                                       '<T>/home/watch/s1.json',
                                       {'sig': [['spec', 'building', 'abc']], 'n': 3, 'reported': '止まったセッションを 3 回起こしたが進まない。セッションを開いて確かめる'}]]],
              'wake_limit_reached_wins_over_a_missing_cwd': [None,
                                                             [['alive', 4242, 12.5],
                                                              ['quiet', 600],
                                                              ['reasons', 's1'],
                                                              ['awaiting', 'spec'],
                                                              ['others_alive', 's1'],
                                                              ['signature'],
                                                              ['report',
                                                               's1',
                                                               ['<T>/spec'],
                                                               '止まったセッションを 3 回起こしたが進まない。セッションを開いて確かめる',
                                                               {'sig': [['spec', 'building', 'abc']], 'n': 3}],
                                                              ['save',
                                                               '<T>/home/watch/s1.json',
                                                               {'sig': [['spec', 'building', 'abc']],
                                                                'n': 3,
                                                                'reported': '止まったセッションを 3 回起こしたが進まない。セッションを開いて確かめる'}]]],
              'wake_limit_reached_after_a_limited_log_gives_one_back': [None,
                                                                        [['alive', 4242, 12.5],
                                                                         ['quiet', 600],
                                                                         ['reasons', 's1'],
                                                                         ['awaiting', 'spec'],
                                                                         ['others_alive', 's1'],
                                                                         ['signature'],
                                                                         ['wake',
                                                                          's1',
                                                                          {'pid': 4242,
                                                                           'started': 12.5,
                                                                           'mode': 'auto',
                                                                           'cwd': '<T>/repo',
                                                                           'transcript': 't.jsonl',
                                                                           'at': 1.0},
                                                                          {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': '<T>/limited.log'}],
                                                                         ['save',
                                                                          '<T>/home/watch/s1.json',
                                                                          {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': 'LOGFILE'}]]],
              'one_below_the_wake_limit_wakes': [None,
                                                 [['alive', 4242, 12.5],
                                                  ['quiet', 600],
                                                  ['reasons', 's1'],
                                                  ['awaiting', 'spec'],
                                                  ['others_alive', 's1'],
                                                  ['signature'],
                                                  ['wake',
                                                   's1',
                                                   {'pid': 4242,
                                                    'started': 12.5,
                                                    'mode': 'auto',
                                                    'cwd': '<T>/repo',
                                                    'transcript': 't.jsonl',
                                                    'at': 1.0},
                                                   {'sig': [['spec', 'building', 'abc']], 'n': 3}],
                                                  ['save',
                                                   '<T>/home/watch/s1.json',
                                                   {'sig': [['spec', 'building', 'abc']], 'n': 3, 'log': 'LOGFILE'}]]],
              'cwd_is_not_a_directory': [None,
                                         [['alive', 4242, 12.5],
                                          ['quiet', 600],
                                          ['reasons', 's1'],
                                          ['awaiting', 'spec'],
                                          ['others_alive', 's1'],
                                          ['signature'],
                                          ['report',
                                           's1',
                                           ['<T>/spec'],
                                           'セッションの作業の場所が無い。セッションを開いて確かめる',
                                           {'sig': [['spec', 'building', 'abc']], 'n': 0}],
                                          ['save',
                                           '<T>/home/watch/s1.json',
                                           {'sig': [['spec', 'building', 'abc']], 'n': 0, 'reported': 'セッションの作業の場所が無い。セッションを開いて確かめる'}]]],
              'cwd_is_not_a_string': [None,
                                      [['alive', 4242, 12.5],
                                       ['quiet', 600],
                                       ['reasons', 's1'],
                                       ['awaiting', 'spec'],
                                       ['others_alive', 's1'],
                                       ['signature'],
                                       ['report', 's1', ['<T>/spec'], 'セッションの作業の場所が無い。セッションを開いて確かめる', {'sig': [['spec', 'building', 'abc']], 'n': 0}],
                                       ['save',
                                        '<T>/home/watch/s1.json',
                                        {'sig': [['spec', 'building', 'abc']], 'n': 0, 'reported': 'セッションの作業の場所が無い。セッションを開いて確かめる'}]]],
              'cwd_is_absent': [None,
                                [['alive', 4242, 12.5],
                                 ['quiet', 600],
                                 ['reasons', 's1'],
                                 ['awaiting', 'spec'],
                                 ['others_alive', 's1'],
                                 ['signature'],
                                 ['report', 's1', ['<T>/spec'], 'セッションの作業の場所が無い。セッションを開いて確かめる', {'sig': [['spec', 'building', 'abc']], 'n': 0}],
                                 ['save',
                                  '<T>/home/watch/s1.json',
                                  {'sig': [['spec', 'building', 'abc']], 'n': 0, 'reported': 'セッションの作業の場所が無い。セッションを開いて確かめる'}]]],
              'wake': [None,
                       [['alive', 4242, 12.5],
                        ['quiet', 600],
                        ['reasons', 's1'],
                        ['awaiting', 'spec'],
                        ['others_alive', 's1'],
                        ['signature'],
                        ['wake',
                         's1',
                         {'pid': 4242, 'started': 12.5, 'mode': 'auto', 'cwd': '<T>/repo', 'transcript': 't.jsonl', 'at': 1.0},
                         {'sig': [['spec', 'building', 'abc']], 'n': 1}],
                        ['save', '<T>/home/watch/s1.json', {'sig': [['spec', 'building', 'abc']], 'n': 1, 'log': 'LOGFILE'}]]],
              'wake_with_a_bad_count_in_the_file': [None,
                                                    [['alive', 4242, 12.5],
                                                     ['quiet', 600],
                                                     ['reasons', 's1'],
                                                     ['awaiting', 'spec'],
                                                     ['others_alive', 's1'],
                                                     ['signature'],
                                                     ['wake',
                                                      's1',
                                                      {'pid': 4242,
                                                       'started': 12.5,
                                                       'mode': 'auto',
                                                       'cwd': '<T>/repo',
                                                       'transcript': 't.jsonl',
                                                       'at': 1.0},
                                                      {'sig': [['spec', 'building', 'abc']], 'n': 2}],
                                                     ['save',
                                                      '<T>/home/watch/s1.json',
                                                      {'sig': [['spec', 'building', 'abc']], 'n': 2, 'log': 'LOGFILE'}]]],
              'wake_fails_to_start': [None,
                                      [['alive', 4242, 12.5],
                                       ['quiet', 600],
                                       ['reasons', 's1'],
                                       ['awaiting', 'spec'],
                                       ['others_alive', 's1'],
                                       ['signature'],
                                       ['wake',
                                        's1',
                                        {'pid': 4242, 'started': 12.5, 'mode': 'auto', 'cwd': '<T>/repo', 'transcript': 't.jsonl', 'at': 1.0},
                                        {'sig': [['spec', 'building', 'abc']], 'n': 1}],
                                       ['report',
                                        's1',
                                        ['<T>/spec'],
                                        '止まったセッションを起こす claude を起動できない（OSError）。PATH を確かめ、セッションを開いて続ける',
                                        {'sig': [['spec', 'building', 'abc']], 'n': 1}],
                                       ['save',
                                        '<T>/home/watch/s1.json',
                                        {'sig': [['spec', 'building', 'abc']],
                                         'n': 1,
                                         'reported': '止まったセッションを起こす claude を起動できない（OSError）。PATH を確かめ、セッションを開いて続ける'}]]]}}


@pytest.mark.parametrize("name", list(INPUT_KINDS))
def test_input_kinds_returns_what_it_returned_before_the_split(tmp_path, name):
    assert run_input_kinds(tmp_path, name) == EXPECTED["input_kinds"][name]


@pytest.mark.parametrize("name", list(CHECK))
def test_check_returns_what_it_returned_before_the_split(tmp_path, name):
    assert run_check(tmp_path, name) == EXPECTED["check"][name]


@pytest.mark.parametrize("name", list(TICK))
def test_tick_one_calls_what_it_called_before_the_split(tmp_path, monkeypatch, name):
    assert run_tick(tmp_path, monkeypatch, name) == EXPECTED["tick_one"][name]
