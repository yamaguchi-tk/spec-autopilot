"""範囲が「マージ・デプロイ・QA まで」の spec でマージを記録した後に `autopilot.py qa` を打つ（期待する動作 B1 は qa.md の行とコマンドの両方で確かめる。判定の表は test_goal_loop.py の r9_）。
`- デプロイの確かめ:` の workflow（`、` で区切る）のマージの commit での実行を `gh run list` で読み、失敗は workflow の名前と URL を ERROR に出して rc 1、未完了は「待つ」と出して rc 3。
全部成功したら `## 物差し` の `- QA B1:` のコマンド（1 行に 1 本）を回し、0 以外のコマンドごとにコマンド・終了コード・出力の最後の 20 行を ERROR に出して rc 1、全部 0 なら done を記録して rc 0。
`- デプロイの起動:` が「なし（マージした commit で QA）」なら workflow を待たずに回す。gh は偽物（PATH の先頭）で返す。偽物は、マージの commit を `gh pr view` の mergeCommit の oid で、実行を `gh run list` の JSON（--commit・--workflow の絞り込みに応える）で返す。"""
import json
import os
import sys
import time
from pathlib import Path

import pytest

from test_min_fixtures import git, gh_log, green, out, repo, run, runs, state, stop_hook, written_in_the_old_way  # noqa: F401（repo は fixture）

SCOPE = "マージ・デプロイ・QA まで"
MERGE_OID = "0123456789abcdef0123456789abcdef01234567"
OTHER_OID = "fedcba9876543210fedcba9876543210fedcba98"
FAKE_GH = """#!PYTHON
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
    oid = read("merge_oid").strip()
    if jq is None:
        print(json.dumps({"headRefOid": "", "mergeCommit": {"oid": oid}, "state": "MERGED"}))
    elif "mergeCommit" in jq:
        print(oid)
    sys.exit(0)
if args[:2] == ["repo", "view"]:
    print(read("default_branch", "main").strip())
    sys.exit(int(read("repo.rc", "0")))
if args[:2] == ["run", "list"]:
    rows = json.loads(read("runs.json", "[]"))
    for key, field in (("--commit", "headSha"), ("--workflow", "workflowName")):
        if opt(key) is not None:
            rows = [r for r in rows if r[field] == opt(key).removesuffix(".yml").removesuffix(".yaml")]  # workflow はファイル名でも引ける
    if opt("--branch") is not None:
        rows = [r for r in rows if r.get("headBranch", "main") == opt("--branch")]
    rows = rows[:int(opt("--limit") or 20)]
    if "--json" in args:
        print(json.dumps(rows))
    else:
        for r in rows:
            print("\\t".join([r["status"], r["conclusion"], r["workflowName"], r["url"]]))
    sys.exit(0)
sys.exit(0)
""".replace("PYTHON", sys.executable)
LOOP_FAIL = "import sys\nfor i in range(1, 31):\n    print('line', i)\nsys.exit(4)\n"
MARK = "import pathlib, sys\nwith open(sys.argv[1], 'a') as f:\n    f.write('ran\\n')\nprint('PASS-OUTPUT')\n"
FILES = {"qa_fail.py": LOOP_FAIL, "qa_fail2.py": "import sys\nprint('boom-second')\nsys.exit(5)\n", "qa_mark.py": MARK}


def gh_dir():
    return Path(os.environ["FAKE_GH_DIR"])


def set_runs(*rows):
    """rows: (workflow, status, conclusion[, sha]) 。新しい順に並べる。"""
    data = [{"name": w, "workflowName": w, "displayTitle": "merge", "status": s, "conclusion": c, "headSha": rest[0] if rest else MERGE_OID,
             "url": f"https://example.test/runs/{w}", "databaseId": 100 + i} for i, (w, s, c, *rest) in enumerate(rows)]
    (gh_dir() / "runs.json").write_text(json.dumps(data), encoding="utf-8")


def as_file_names(deploy):
    """deploy（`、` 区切りの workflow 名）を、lint が求めるファイル名（`.yml`）の書き方にする。"""
    return "、".join(n if n.endswith((".yml", ".yaml")) else f"{n}.yml" for n in deploy.split("、") if n)


def qa_text(qa, deploy="deploy", launch="マージで自動（push の workflow）"):
    ruler = ("- R1: `python3 tests/accept_r1.py`\n- R2: なし（目で見る）\n- 守る: tests/accept_r*.py\n- 逃げ道の許可: なし\n"
             + "".join(f"- QA B1: `{c}`\n" for c in qa))
    return (f"# demo\n\n## 要点\n- できあがるもの: demo\n- できないこと: なし\n- 例: なし\n\n## 目的\n足す。\n\n## 課題\n今は足せない。\n\n"
            "## 期待する動作\n- B1: 動作 B1\n\n## QA 方法\n- B1: 手順 B1\n\n## 先に決めること\n- なし（保存先も公開する名前も作らない）\n\n"
            f"## 要件\n- R1: 要件 R1\n- R2: 要件 R2\n\n## 物差し\n{ruler}\n"
            f"## 自走の範囲\n- 範囲: {SCOPE}\n- 人の作業: なし（手元だけで確かめる）\n- デプロイの起動: {launch}\n- デプロイの確かめ: {as_file_names(deploy)}\n")


@pytest.fixture
def qa_repo(repo, tmp_path):
    """repo の偽の gh を、run list と pr view の mergeCommit に応える偽物に替える。"""
    gh = tmp_path / "bin" / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    (gh_dir() / "merge_oid").write_text(MERGE_OID, encoding="utf-8")
    return repo


def merged(repo, tmp_path, qa=None, **kw):
    """green → merge（範囲は「マージ・デプロイ・QA まで」）。(spec のディレクトリ, QA が回ると足される印のファイル) を返す。"""
    mark = tmp_path / "qa-marker"
    qa = qa if qa is not None else [f"python3 qa_mark.py {mark}"]
    old = kw.get("launch", "").startswith("なし")  # 新しい lint は「なし」の起動を承認しないので、承認と green の後に書き換える
    good = {"launch": "マージで自動（push の workflow）", "deploy": "deploy"}
    d = green(repo, text=qa_text(qa, **(kw | good if old else kw)), files=FILES)
    if old:
        written_in_the_old_way(d, "- デプロイの起動: マージで自動（push の workflow）\n- デプロイの確かめ: deploy.yml\n", f"- デプロイの起動: {kw['launch']}\n- デプロイの確かめ: {as_file_names(kw.get('deploy', 'deploy'))}\n")
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    (d / "qa.md").write_text("- B1: 満たす\n", encoding="utf-8")
    later = time.time() + 100
    os.utime(d / "qa.md", (later, later))
    return d, mark


def ran(mark):
    return mark.read_text(encoding="utf-8").count("ran") if mark.exists() else 0


def run_lists():
    return [x for x in gh_log() if x.startswith("run list")]


def test_qa_runs_every_qa_command_and_records_done_when_all_deploy_workflows_succeeded_on_the_merge_commit(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path, deploy="deploy、smoke")
    set_runs(("deploy", "completed", "success"), ("smoke", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(mark) == 1
    assert state(d)["phase"] == "done" and "merged" in state(d)
    assert runs("done") and all(x["version"] and "active_min" in x for x in runs("done"))


def test_qa_ignores_runs_of_other_commits_when_reading_the_merge_commit_runs(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path)
    set_runs(("deploy", "completed", "failure", OTHER_OID), ("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(mark) == 1


def test_qa_names_the_failed_workflow_and_its_url_and_does_not_run_qa_with_rc_1(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path, deploy="deploy、smoke")
    set_runs(("deploy", "completed", "success"), ("smoke", "completed", "failure"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "ERROR" in out(r)
    assert "smoke" in out(r) and "https://example.test/runs/smoke" in out(r)
    assert ran(mark) == 0


def test_qa_says_wait_with_rc_3_and_does_not_run_qa_while_a_workflow_is_not_finished(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path)
    for status in ("in_progress", "queued"):
        set_runs(("deploy", status, ""))
        r = run(qa_repo, "qa", str(d))
        assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r), out(r)
    assert ran(mark) == 0
    assert stop_hook(qa_repo)[1] is None


def test_qa_waits_with_rc_3_when_the_merge_commit_has_no_run_yet(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path)
    set_runs(("deploy", "completed", "success", OTHER_OID))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 3 and "待つ" in out(r)
    assert ran(mark) == 0


def test_qa_failure_wins_over_a_workflow_still_running_and_success_plus_running_waits(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path, deploy="deploy、smoke")
    set_runs(("deploy", "completed", "failure"), ("smoke", "in_progress", ""))
    assert run(qa_repo, "qa", str(d)).returncode == 1
    set_runs(("deploy", "completed", "success"), ("smoke", "in_progress", ""))
    assert run(qa_repo, "qa", str(d)).returncode == 3
    assert ran(mark) == 0


def test_qa_runs_the_qa_commands_once_after_a_wait_turns_into_success(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path)
    set_runs(("deploy", "in_progress", ""))
    assert run(qa_repo, "qa", str(d)).returncode == 3
    set_runs(("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(mark) == 1


def test_qa_runs_the_qa_commands_without_reading_workflows_when_the_launch_is_none(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path, deploy="", launch="なし（マージした commit で QA）")
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0, out(r)
    assert ran(mark) == 1 and not run_lists()


def test_qa_lists_each_failing_command_with_its_exit_code_and_last_20_lines_and_still_runs_the_rest(qa_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d, _ = merged(qa_repo, tmp_path, qa=["python3 qa_fail.py", f"python3 qa_mark.py {mark}", "python3 qa_fail2.py"], deploy="", launch="なし（マージした commit で QA）")
    r = run(qa_repo, "qa", str(d))
    text = out(r)
    assert r.returncode == 1 and "ERROR" in text
    assert "python3 qa_fail.py" in text and "終了コード 4" in text and "line 30" in text and "line 11" in text and "line 10\n" not in text
    assert "python3 qa_fail2.py" in text and "終了コード 5" in text and "boom-second" in text
    assert "PASS-OUTPUT" not in text and ran(mark) == 1


def test_qa_refuses_before_a_merge_is_recorded_and_does_not_run_qa(qa_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = green(qa_repo, text=qa_text([f"python3 qa_mark.py {mark}"]), files=FILES)  # マージの前
    set_runs(("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and "merge" in out(r)
    assert ran(mark) == 0


def test_qa_refuses_a_spec_whose_scope_is_pr_only_and_does_not_run_qa(qa_repo, tmp_path):
    mark = tmp_path / "qa-marker"
    d = green(qa_repo, text=qa_text([f"python3 qa_mark.py {mark}"]).replace(SCOPE, "PR まで"), files=FILES)
    set_runs(("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and "PR まで" in out(r)
    assert ran(mark) == 0


def test_qa_asks_for_the_merged_branch_after_moving_to_a_new_branch(qa_repo, tmp_path):
    git(qa_repo, "switch", "-q", "-c", "first-pr")
    d, mark = merged(qa_repo, tmp_path)
    git(qa_repo, "switch", "-q", "-c", "next-pr")  # 今のブランチには PR が無いので、名指ししないとマージの commit を読めない
    set_runs(("deploy", "completed", "success"))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 0 and ran(mark) == 1, out(r)
    assert [x for x in gh_log() if "mergeCommit" in x] == ["pr view first-pr --json mergeCommit --jq .mergeCommit.oid"]
