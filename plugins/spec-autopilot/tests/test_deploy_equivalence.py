"""deploy.py の production・scope_lint・scope_errors の戻り値を、複雑度を下げる前の実装が返した値（EXPECTED）と突き合わせる。
入力は spec と state と待ちの記録を直に組み、各枝（同じ時刻の記録・parked だけ・範囲・値の誤り・デプロイの待ち・qa の park）を 1 本ずつ通す。"""
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import deploy  # noqa: E402

FULL, MERGE, PR = deploy.FULL, deploy.MERGE, deploy.PR
REVERT = deploy.REVERT
CMD = "コマンド: ./deploy.sh"
NODEP = deploy.NO_DEPLOY
BASE_ROWS = {"範囲": FULL, "QA の環境": "本番", "QA の書き込み先": "#test", "デプロイの起動": "マージで自動",
             "デプロイの確かめ": "deploy", "ロールバック": REVERT, "AWS の profile": "なし"}


def spec(rows=None, drop=(), extra="", local=False, approve="", section=True):
    vals = {**BASE_ROWS, **(rows or {})}
    lines = [f"- {k}: {v}".rstrip() for k, v in vals.items() if k not in drop]
    table = ("| 要件 | 段 | 確かめ方 | 合格基準 |\n|---|---|---|---|\n| R1 | 手元で実物 | x | y |\n" if local else
             "| 要件 | 確かめ方 | 合格基準 |\n|---|---|---|\n| R1 | x | y |\n")
    body = "\n".join(lines) + "\n" + extra
    scope = f"## 自走の範囲\n{body}\n" if section else ""
    return f"# t\n\n## 要件\n- R1: a\n\n## QA の方向性\n{table}\n{approve}- 目的の確かめ: R1\n\n## 制約\n- 予算: 60 分\n\n{scope}"


def build(tmp_path, text, awaits=(), **state):
    d = tmp_path / "spec"
    d.mkdir()
    (d / "spec.md").write_text(text, encoding="utf-8")
    if awaits:
        (d / "awaits.jsonl").write_text("".join(json.dumps(a) + "\n" for a in awaits), encoding="utf-8")
    s = {"budget_min": 60, "post_budget_min": 60, "approved_at": 1.0, **state}
    if s.get("merges") and "merged_at" not in s:
        s["merged_at"] = time.time()
    return d, s


def merge(sha, at, **kw):
    return {"sha": sha, "at": at, **kw}


def dep(sha, result, at):
    return {"kind": "deploy", "sha": sha, "result": result, "at": at}


def smoke(result, at):
    return {"at": at, "smoke": result}


def park(kind, merges, at=0, **kw):
    return {"kind": kind, "merges": merges, "at": at, "op": kind, "reason": "r", **kw}


# 名前: (spec の引数, 待ちの記録, state)
PRODUCTION = {
    "no_merges": ({}, [], {}),
    "only_smoke_is_none": ({}, [], {"qa_runs": [smoke("pass", 5)]}),
    "parked_and_smoke_only_is_none": ({}, [], {"parked": [park("deploy", 1, 4)], "qa_runs": [smoke("pass", 5)]}),
    "merge_only_is_unknown": ({}, [], {"merges": [merge("m1", 10)]}),
    "deploy_success_then_pass_is_confirmed": ({}, [dep("m1", "success", 20)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "deploy_failure_then_pass_stays_unknown": ({}, [dep("m1", "failure", 20)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "pass_before_deploy_does_not_confirm": ({}, [dep("m1", "success", 40)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "smoke_fail_is_broken": ({}, [dep("m1", "success", 20)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("fail", 30)]}),
    "smoke_unknown_is_broken": ({}, [], {"merges": [merge("m1", 10)], "qa_runs": [smoke("unknown", 30)]}),
    "pass_after_broken_stays_broken": ({}, [], {"merges": [merge("m1", 10)], "qa_runs": [smoke("fail", 30), smoke("pass", 40)]}),
    "merge_after_broken_stays_broken": ({}, [], {"merges": [merge("m1", 10), merge("m2", 35)], "qa_runs": [smoke("fail", 30)]}),
    "old_deploy_after_broken_stays_broken": ({}, [dep("m1", "success", 40)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("fail", 30)]}),
    "failed_deploy_after_broken_stays_broken": ({}, [dep("m2", "failure", 50)], {"merges": [merge("m1", 10), merge("m2", 35)], "qa_runs": [smoke("fail", 30), smoke("pass", 60)]}),
    "new_deploy_success_leaves_broken": ({}, [dep("m2", "success", 50)], {"merges": [merge("m1", 10), merge("m2", 35)], "qa_runs": [smoke("fail", 30), smoke("pass", 60)]}),
    "same_time_merge_and_deploy": ({}, [dep("m1", "success", 10)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 10)]}),
    "same_time_parked_and_smoke_confirms": ({}, [dep("m1", "failure", 20)], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 30)], "qa_runs": [smoke("pass", 30)]}),
    "smoke_before_parked_does_not_confirm": ({}, [dep("m1", "failure", 20)], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 40)], "qa_runs": [smoke("pass", 30)]}),
    "parked_without_failure_does_not_confirm": ({}, [], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 20)], "qa_runs": [smoke("pass", 30)]}),
    "parked_rollback_merge_does_not_confirm": ({}, [dep("m1", "failure", 20)], {"merges": [merge("m1", 10, rollback=True)], "parked": [park("deploy", 1, 25)], "qa_runs": [smoke("pass", 30)]}),
    "parked_with_a_req_or_bad_index_is_ignored": ({}, [dep("m1", "failure", 20)], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 25, req="R1"), park("deploy", 5, 25), {"kind": "deploy", "merges": 1}], "qa_runs": [smoke("pass", 30)]}),
    "rolled_back_is_unknown": ({}, [], {"rolled_back": [{"at": 20}]}),
    "rolled_back_then_pass_is_restored": ({}, [], {"merges": [merge("m1", 10)], "rolled_back": [{"at": 20}], "qa_runs": [smoke("pass", 30)]}),
    "rolled_back_then_fail_is_broken": ({}, [], {"merges": [merge("m1", 10)], "rolled_back": [{"at": 20}], "qa_runs": [smoke("fail", 30)]}),
    "rollback_merge_then_pass_is_restored": ({}, [dep("m2", "success", 40)], {"merges": [merge("m1", 10), merge("m2", 30, rollback=True)], "qa_runs": [smoke("pass", 50)]}),
    "deploy_of_unknown_sha_is_ignored": ({}, [dep("zz", "success", 20)], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "non_deploy_awaits_are_ignored": ({}, [{"kind": "ci", "sha": "m1", "result": "success", "at": 20}], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "command_start_skips_a_parked_merge": ({"rows": {"デプロイの起動": CMD}}, [], {"merges": [merge("m1", 10), merge("m2", 30)], "parked": [park("deploy", 1, 20)]}),
    "command_start_parked_only_merge_is_none": ({"rows": {"デプロイの起動": CMD}}, [], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 20)], "qa_runs": [smoke("pass", 30)]}),
    "command_start_counts_a_parked_rollback_merge": ({"rows": {"デプロイの起動": CMD}}, [], {"merges": [merge("m1", 10, rollback=True)], "parked": [park("deploy", 1, 20)]}),
    "auto_start_counts_a_parked_merge": ({}, [], {"merges": [merge("m1", 10)], "parked": [park("deploy", 1, 20)]}),
    "no_deploy_merge_then_pass_is_confirmed": ({"rows": {"デプロイの起動": NODEP, "デプロイの確かめ": ""}}, [], {"merges": [merge("m1", 10)], "qa_runs": [smoke("pass", 30)]}),
    "no_deploy_merge_after_broken_is_unknown": ({"rows": {"デプロイの起動": NODEP, "デプロイの確かめ": ""}}, [], {"merges": [merge("m1", 10), merge("m2", 40)], "qa_runs": [smoke("fail", 30), smoke("pass", 20)]}),
    "no_deploy_merge_after_broken_then_pass": ({"rows": {"デプロイの起動": NODEP, "デプロイの確かめ": ""}}, [], {"merges": [merge("m1", 10), merge("m2", 40)], "qa_runs": [smoke("fail", 30), smoke("pass", 50)]}),
    "merge_scope_is_none": ({"rows": {"範囲": MERGE}}, [], {"merges": [merge("m1", 10)]}),
    "no_deployed_requirements_is_none": ({"local": True}, [], {"merges": [merge("m1", 10)]}),
}

LINT_EXTRA_APPROVE = "- unverified の承認: R1（夜は確かめられない）\n"
LINT_ROOT = "root"
LINT = {
    "no_section": dict(section=False),
    "good_full": dict(),
    "missing_rows": dict(drop=("QA の環境", "ロールバック")),
    "duplicate_row": dict(extra="- 範囲: マージまで\n- 通知: なし\n- 通知: なし\n"),
    "bad_scope": dict(rows={"範囲": "どこか"}),
    "bad_notify": dict(extra="- 通知: メール\n"),
    "good_notify": dict(extra="- 通知: Slack の DM\n"),
    "bad_profile": dict(rows={"AWS の profile": "a b"}),
    "good_profile": dict(rows={"AWS の profile": "dev-1.x"}),
    "empty_profile": dict(rows={"AWS の profile": ""}),
    "bad_rollback": dict(rows={"ロールバック": "戻す"}),
    "command_rollback": dict(rows={"ロールバック": CMD}),
    "bad_start": dict(rows={"デプロイの起動": "手で"}),
    "command_start_full_deployed": dict(rows={"デプロイの起動": CMD}),
    "command_start_full_local": dict(rows={"デプロイの起動": CMD, "デプロイの確かめ": ""}, local=True),
    "no_deploy_with_check": dict(rows={"デプロイの起動": NODEP}),
    "no_deploy_full_deployed": dict(rows={"デプロイの起動": NODEP, "デプロイの確かめ": ""}),
    "no_deploy_full_local": dict(rows={"デプロイの起動": NODEP, "デプロイの確かめ": ""}, local=True),
    "full_all_empty_deployed": dict(rows={k: "" for k in deploy.REQUIRED_FOR_FULL}),
    "full_all_empty_local": dict(rows={k: "" for k in deploy.REQUIRED_FOR_FULL}, local=True),
    "full_local_auto_empty_check": dict(rows={"デプロイの確かめ": ""}, local=True),
    "merge_scope_deployed": dict(rows={"範囲": MERGE}),
    "pr_scope_deployed": dict(rows={"範囲": PR}),
    "merge_scope_deployed_approved": dict(rows={"範囲": MERGE}, approve=LINT_EXTRA_APPROVE),
    "merge_scope_local": dict(rows={"範囲": MERGE}, local=True),
    "workflow_name_missing": dict(rows={"デプロイの確かめ": "nope"}, root=True),
    "workflow_file_name_given": dict(rows={"デプロイの確かめ": "d.yml"}, root=True),
    "workflow_name_ok": dict(rows={"デプロイの確かめ": "Deploy"}, root=True),
    "workflow_names_mixed": dict(rows={"デプロイの確かめ": "Deploy、x、d"}, root=True),
    "comment_block_rows_are_ignored": dict(extra="<!-- - 通知: メール -->\n"),
}

# 名前: (spec の引数, 待ちの記録, state)。merge の確かめ（今の HEAD を含むマージ）は git の外では取れないので、多くは merge を park で免除する
M1 = {"merges": [merge("m1", 10)]}
PM = park("merge", 1)
ERRORS = {
    "pr_scope_is_empty": ({"rows": {"範囲": PR}}, [], {}),
    "merge_scope_no_merge_check": ({"rows": {"範囲": MERGE}}, [], {}),
    "merge_scope_merge_parked": ({"rows": {"範囲": MERGE}}, [], {"parked": [park("merge", 0)]}),
    "full_no_merge_check_and_no_deploy_wait": ({}, [], {}),
    "no_deploy_returns_after_merge_check": ({"rows": {"デプロイの起動": NODEP, "デプロイの確かめ": ""}}, [], {}),
    "no_deploy_broken_production": ({"rows": {"デプロイの起動": NODEP, "デプロイの確かめ": ""}}, [], {**M1, "parked": [PM], "qa_runs": [smoke("fail", 30)]}),
    "no_deploy_stage_command_local": ({"rows": {"デプロイの起動": CMD, "デプロイの確かめ": ""}, "local": True}, [], {**M1, "parked": [PM]}),
    "deploy_not_awaited": ({}, [], {**M1, "parked": [PM]}),
    "deploy_not_awaited_no_merges": ({}, [], {"parked": [park("merge", 0)]}),
    "deploy_parked": ({}, [], {**M1, "parked": [PM, park("deploy", 1)]}),
    "deploy_parked_after_failure_local_needs_smoke": ({"local": True}, [dep("m1", "failure", 20)], {**M1, "parked": [PM, park("deploy", 1, 25)]}),
    "deploy_parked_after_failure_local_with_smoke": ({"local": True}, [dep("m1", "failure", 20)], {**M1, "parked": [PM, park("deploy", 1, 25)], "qa_runs": [smoke("pass", 30)]}),
    "deploy_parked_after_failure_deployed_spec": ({}, [dep("m1", "failure", 20)], {**M1, "parked": [PM, park("deploy", 1, 25)]}),
    "deploy_exhausted": ({"local": True}, [dep(f"m{i}", "failure", 20 + i) for i in (1, 2, 3)],
                         {"merges": [merge(f"m{i}", 10 + i) for i in (1, 2, 3)], "parked": [park("merge", 3)]}),
    "deploy_failed_within_limit": ({"local": True}, [dep(f"m{i}", "failure", 20 + i) for i in (1, 2)],
                                   {"merges": [merge(f"m{i}", 10 + i) for i in (1, 2)], "parked": [park("merge", 2)]}),
    "deployed_local_spec_no_smoke_needed": ({"local": True}, [dep("m1", "success", 20)], {**M1, "parked": [PM]}),
    "deployed_local_spec_failed_then_success_needs_smoke": ({"local": True}, [dep("m1", "failure", 20), dep("m1", "success", 25)], {**M1, "parked": [PM]}),
    "deployed_local_spec_failed_then_success_with_smoke": ({"local": True}, [dep("m1", "failure", 20), dep("m1", "success", 25)], {**M1, "parked": [PM], "qa_runs": [smoke("pass", 30)]}),
    "late_requirements_no_qa": ({}, [dep("m1", "success", 20)], {**M1, "parked": [PM]}),
    "late_requirements_qa_before_deploy": ({}, [dep("m1", "success", 20)], {**M1, "parked": [PM], "qa_runs": [{"at": 15}]}),
    "late_requirements_qa_after_deploy": ({}, [dep("m1", "success", 20)], {**M1, "parked": [PM], "qa_runs": [{"at": 25, "smoke": "pass"}]}),
    "late_requirements_qa_parked": ({}, [dep("m1", "success", 20)], {**M1, "parked": [PM, park("qa", 1)]}),
    "late_requirements_unconfirmed_production_blocks_early": ({}, [dep("m1", "success", 20)], {**M1, "parked": [PM], "qa_runs": [{"at": 25, "smoke": "fail"}]}),
    "merge_error_stops_the_deploy_checks": ({}, [dep("m1", "success", 20)], {**M1}),
    "timeout_parks_the_deploy": ({}, [{"kind": "deploy", "sha": "m1", "result": "timeout", "at": 20}], {**M1, "parked": [PM]}),
}

EXPECTED = {
    "production": {
        "no_merges": None,
        "only_smoke_is_none": None,
        "parked_and_smoke_only_is_none": None,
        "merge_only_is_unknown": deploy.UNKNOWN,
        "deploy_success_then_pass_is_confirmed": deploy.CONFIRMED,
        "deploy_failure_then_pass_stays_unknown": deploy.UNKNOWN,
        "pass_before_deploy_does_not_confirm": deploy.UNKNOWN,
        "smoke_fail_is_broken": deploy.BROKEN,
        "smoke_unknown_is_broken": deploy.BROKEN,
        "pass_after_broken_stays_broken": deploy.BROKEN,
        "merge_after_broken_stays_broken": deploy.BROKEN,
        "old_deploy_after_broken_stays_broken": deploy.BROKEN,
        "failed_deploy_after_broken_stays_broken": deploy.BROKEN,
        "new_deploy_success_leaves_broken": deploy.CONFIRMED,
        "same_time_merge_and_deploy": deploy.CONFIRMED,
        "same_time_parked_and_smoke_confirms": deploy.CONFIRMED,
        "smoke_before_parked_does_not_confirm": deploy.UNKNOWN,
        "parked_without_failure_does_not_confirm": deploy.UNKNOWN,
        "parked_rollback_merge_does_not_confirm": deploy.UNKNOWN,
        "parked_with_a_req_or_bad_index_is_ignored": deploy.UNKNOWN,
        "rolled_back_is_unknown": deploy.UNKNOWN,
        "rolled_back_then_pass_is_restored": deploy.RESTORED,
        "rolled_back_then_fail_is_broken": deploy.BROKEN,
        "rollback_merge_then_pass_is_restored": deploy.RESTORED,
        "deploy_of_unknown_sha_is_ignored": deploy.UNKNOWN,
        "non_deploy_awaits_are_ignored": deploy.UNKNOWN,
        "command_start_skips_a_parked_merge": deploy.UNKNOWN,
        "command_start_parked_only_merge_is_none": None,
        "command_start_counts_a_parked_rollback_merge": deploy.UNKNOWN,
        "auto_start_counts_a_parked_merge": deploy.UNKNOWN,
        "no_deploy_merge_then_pass_is_confirmed": deploy.CONFIRMED,
        "no_deploy_merge_after_broken_is_unknown": deploy.UNKNOWN,
        "no_deploy_merge_after_broken_then_pass": deploy.CONFIRMED,
        "merge_scope_is_none": None,
        "no_deployed_requirements_is_none": None,
    },
    "scope_lint": {
        'no_section': [['spec.md に「## 自走の範囲」の節が無い（範囲・QA の環境・QA の書き込み先・デプロイの起動・デプロイの確かめ・ロールバック・AWS の profile の 6 行）'], []],
        'good_full': [[], []],
        'missing_rows': [['自走の範囲に `- QA の環境:` の行が無い', '自走の範囲に `- ロールバック:` の行が無い'], []],
        'duplicate_row': [['自走の範囲に `- 範囲:` が 2 本以上ある（1 本にする）', '自走の範囲に `- 通知:` が 2 本以上ある（1 本にする）', '範囲が「マージまで」なので、デプロイ後の R1 は夜の間に確かめられない。`- unverified の承認: R1（<理由>）` を書くか、範囲を「マージ・デプロイ・QA まで」にする'], []],
        'bad_scope': [['自走の範囲の `- 範囲:` は「マージ・デプロイ・QA まで」「マージまで」「PR まで」のどれか（今は「どこか」）'], []],
        'bad_notify': [['自走の範囲の `- 通知:` は「デスクトップ」「Slack の DM」「なし」のどれか（今は「メール」）'], []],
        'good_notify': [[], []],
        'bad_profile': [['自走の範囲の `- AWS の profile:` は profile の名前か「なし」（今は「a b」）'], []],
        'good_profile': [[], []],
        'empty_profile': [['自走の範囲の `- AWS の profile:` は profile の名前か「なし」（今は「」）'], []],
        'bad_rollback': [['自走の範囲の `- ロールバック:` は「revert の PR をマージし、デプロイの完了を確かめる」か「コマンド: <1 行のコマンド>」か「手順: <人が打つ戻し方>」のどれか（今は「戻す」）'], []],
        'command_rollback': [[], []],
        'bad_start': [['自走の範囲の `- デプロイの起動:` は「マージで自動」か「コマンド: <1 行のコマンド>」か「なし（マージした commit で QA）」のどれか（今は「手で」）'], []],
        'command_start_full_deployed': [[], ['デプロイの起動が「マージで自動」でない（コマンド: ./deploy.sh）。夜の間に agent がこのコマンドを打つ。global の規則が 1 操作ごとの確認を求める形なら、その起動は park になる。承認の前に人に示す']],
        'command_start_full_local': [[], []],
        'no_deploy_with_check': [['デプロイの起動が「なし（マージした commit で QA）」なので `- デプロイの確かめ:` は空にする（待つデプロイが無い）'], []],
        'no_deploy_full_deployed': [[], []],
        'no_deploy_full_local': [[], []],
        'full_all_empty_deployed': [['範囲が「マージ・デプロイ・QA まで」なので `- QA の環境:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- QA の書き込み先:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- デプロイの起動:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- デプロイの確かめ:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- ロールバック:` を書く'], []],
        'full_all_empty_local': [['範囲が「マージ・デプロイ・QA まで」なので `- QA の書き込み先:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- デプロイの起動:` を書く', '範囲が「マージ・デプロイ・QA まで」なので `- デプロイの確かめ:` を書く'], []],
        'full_local_auto_empty_check': [['範囲が「マージ・デプロイ・QA まで」なので `- デプロイの確かめ:` を書く'], []],
        'merge_scope_deployed': [['範囲が「マージまで」なので、デプロイ後の R1 は夜の間に確かめられない。`- unverified の承認: R1（<理由>）` を書くか、範囲を「マージ・デプロイ・QA まで」にする'], []],
        'pr_scope_deployed': [['範囲が「PR まで」なので、デプロイ後の R1 は夜の間に確かめられない。`- unverified の承認: R1（<理由>）` を書くか、範囲を「マージ・デプロイ・QA まで」にする'], []],
        'merge_scope_deployed_approved': [[], []],
        'merge_scope_local': [[], []],
        'workflow_name_missing': [['自走の範囲の `- デプロイの確かめ:` の「nope」は .github/workflows の workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）'], []],
        'workflow_file_name_given': [['自走の範囲の `- デプロイの確かめ:` の「d.yml」は .github/workflows の workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）。ファイル d.yml の workflow の名前は `Deploy`'], []],
        'workflow_name_ok': [[], []],
        'workflow_names_mixed': [['自走の範囲の `- デプロイの確かめ:` の「x」は .github/workflows の workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）', '自走の範囲の `- デプロイの確かめ:` の「d」は .github/workflows の workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）。ファイル d の workflow の名前は `Deploy`'], []],
        'comment_block_rows_are_ignored': [[], []],
    },
    "scope_errors": {
        'pr_scope_is_empty': [],
        'merge_scope_no_merge_check': ['範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）'],
        'merge_scope_merge_parked': [],
        'full_no_merge_check_and_no_deploy_wait': ['範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）'],
        'no_deploy_returns_after_merge_check': ['範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）'],
        'no_deploy_broken_production': ['本番が壊れたまま（smoke の fail・unknown）。直しより先にロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す）'],
        'no_deploy_stage_command_local': [],
        'deploy_not_awaited': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））', '範囲がデプロイを含むのに、最後のマージの commit のデプロイの成功を確かめていない（overnight.py await <dir> --kind deploy。落ちたら references/after-pr.md の 3。できないなら overnight.py park --kind deploy）'],
        'deploy_not_awaited_no_merges': ['範囲がデプロイを含むのに、最後のマージの commit のデプロイの成功を確かめていない（overnight.py await <dir> --kind deploy。落ちたら references/after-pr.md の 3。できないなら overnight.py park --kind deploy）'],
        'deploy_parked': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））'],
        'deploy_parked_after_failure_local_needs_smoke': ['この夜にデプロイが落ちたのに、最後に落ちた後の smoke を記録していない（spec の変えない挙動を本番で確かめて overnight.py qa <dir> --evidence <file> --smoke <pass|fail|unknown>。fail でも戻さずに積む）'],
        'deploy_parked_after_failure_local_with_smoke': [],
        'deploy_parked_after_failure_deployed_spec': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））'],
        'deploy_exhausted': ['デプロイの失敗を直す PR が 2 回とも通らなかった（上限）。直しを続けずに overnight.py park --kind deploy（--reason に、main にデプロイされていない変更が残ることを書く）'],
        'deploy_failed_within_limit': ['範囲がデプロイを含むのに、最後のマージの commit のデプロイの成功を確かめていない（overnight.py await <dir> --kind deploy。落ちたら references/after-pr.md の 3。できないなら overnight.py park --kind deploy）'],
        'deployed_local_spec_no_smoke_needed': [],
        'deployed_local_spec_failed_then_success_needs_smoke': ['この夜にデプロイが落ちたのに、最後に落ちた後の smoke を記録していない（spec の変えない挙動を本番で確かめて overnight.py qa <dir> --evidence <file> --smoke <pass|fail|unknown>。fail でも戻さずに積む）'],
        'deployed_local_spec_failed_then_success_with_smoke': [],
        'late_requirements_no_qa': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））', 'デプロイの後の実環境の QA を記録していない（QA を回して qa.md を書き直し、overnight.py qa <dir> --evidence <file>。できないなら overnight.py park --kind qa）'],
        'late_requirements_qa_before_deploy': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））', 'デプロイの後の実環境の QA を記録していない（QA を回して qa.md を書き直し、overnight.py qa <dir> --evidence <file>。できないなら overnight.py park --kind qa）'],
        'late_requirements_qa_after_deploy': [],
        'late_requirements_qa_parked': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））'],
        'late_requirements_unconfirmed_production_blocks_early': ['本番が壊れたまま（smoke の fail・unknown）。直しより先にロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す）'],
        'merge_error_stops_the_deploy_checks': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））', '範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）'],
        'timeout_parks_the_deploy': ['本番を smoke で確かめていない（デプロイを待ち、spec の変えない挙動を本番で確かめて overnight.py qa --smoke で記録する。確かめられなければ --smoke unknown を記録してロールバック: spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する（戻す PR が通らなければ block --no-rollback で人に示す））'],
    },
}


def call_production(tmp_path, args):
    kw, awaits, state = args
    d, s = build(tmp_path, spec(**kw), awaits, **state)
    return deploy.production(d, s)


def call_lint(tmp_path, kw):
    kw = dict(kw)
    root = None
    if kw.pop("root", False):
        root = tmp_path / "repo"
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "d.yml").write_text("name: Deploy\n", encoding="utf-8")
    d, _ = build(tmp_path, spec(**kw))
    return deploy.scope_lint((d / "spec.md").read_text(encoding="utf-8"), root)


def call_errors(tmp_path, args):
    kw, awaits, state = args
    d, s = build(tmp_path, spec(**kw), awaits, **state)
    return deploy.scope_errors(d, s)


@pytest.mark.parametrize("name", list(PRODUCTION))
def test_production_returns_what_it_returned_before_the_split(tmp_path, name):
    assert call_production(tmp_path, PRODUCTION[name]) == EXPECTED["production"][name]


@pytest.mark.parametrize("name", list(LINT))
def test_scope_lint_returns_what_it_returned_before_the_split(tmp_path, name):
    errors, warnings = call_lint(tmp_path, LINT[name])
    assert [errors, warnings] == EXPECTED["scope_lint"][name]


@pytest.mark.parametrize("name", list(ERRORS))
def test_scope_errors_returns_what_it_returned_before_the_split(tmp_path, name):
    assert call_errors(tmp_path, ERRORS[name]) == EXPECTED["scope_errors"][name]


# 壊れた smoke の記録（at が無い）は、元の実装ではデプロイの段に入るどの枝でも scope_errors が KeyError('at') を上げた
BROKEN_SMOKE = {"qa_runs": [{"smoke": "pass"}], "merged_at": 0}
FAILED_DEPLOY = [dep("m1", "failure", 20)]


@pytest.mark.parametrize("name, state", [
    ("merge_not_confirmed", M1),
    ("merge_confirmed_deploy_not_succeeded", {**M1, "parked": [PM]}),
    ("deploy_parked", {**M1, "parked": [PM, park("deploy", 1, 25)]}),
])
def test_scope_errors_raises_keyerror_at_for_a_smoke_without_at_in_every_deploy_branch(tmp_path, name, state):
    d, s = build(tmp_path, spec(local=True), FAILED_DEPLOY, **state, **BROKEN_SMOKE)
    with pytest.raises(KeyError, match="at"):
        deploy.scope_errors(d, s)


def test_scope_errors_with_a_smoke_that_has_at_returns_the_pre_split_value(tmp_path):
    d, s = build(tmp_path, spec(local=True), FAILED_DEPLOY, merges=[merge("m1", 10)], merged_at=0, qa_runs=[smoke("pass", 30)])
    assert deploy.scope_errors(d, s) == ["範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。"
                                         "マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）"]
