"""物差し（scripts/ruler.py）: `## 物差し` の節の lint、`autopilot.py lock`、守るファイルの検査、受入テストの実行と green、逃げ道の形。
テストの名前は spec（docs/specs/2026-12-11-deterministic-ruler/spec.md）の「## 物差し」が名指しする。"""
import hashlib
import json
import os
import re
import subprocess
import sys

import pytest

from test_autopilot import (GOOD_SPEC, PLUGIN, approve, commit_files, existing_spec, head, implementer_ran, init_spec, make_done, repo, run,  # noqa: F401（repo は fixture）
                            state, stop_hook, user_says, approved)

OVERNIGHT = PLUGIN / "scripts" / "overnight.py"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
SECTION = """## 物差し
- R1: `python3 tests/accept_r1.py`
- R2: なし（ブラウザで操作して確かめる）
- 守る: tests/accept_r*.py、.github/workflows/**
- 逃げ道の許可: なし
"""
ACCEPT = "import pathlib, sys\nwith open('ran.log', 'a') as f:\n    f.write('ran\\n')\nif not pathlib.Path('impl.py').exists():\n    print('missing impl.py')\n    sys.exit(1)\n"
FAILING = "import sys\nsys.exit(1)\n"


def set_section(d, section):
    text = (d / "spec.md").read_text(encoding="utf-8")
    text = re.sub(r"## 物差し\n.*?(?=\n## )", lambda _: section.rstrip("\n") + "\n", text, flags=re.S)
    (d / "spec.md").write_text(text, encoding="utf-8")


def ruled(repo, section=SECTION, commit=True):
    """承認した既存の repo の spec（物差しの節つき）。commit なら、落ちる受入テストと CI の設定を commit する（T1 の実装役の仕事）。"""
    d = existing_spec(repo, size="- 大きさ: M", files={"legacy.py": "x = 1  # noqa: E501\n"})
    set_section(d, section)
    assert approve(repo, d).returncode == 0
    (d / "tasks.md").write_text("- [ ] T1: 受入テスト [R1]\n- [ ] T2: 実装 [R2]\n", encoding="utf-8")
    if commit:
        commit_files(repo, {"tests/accept_r1.py": ACCEPT, ".github/workflows/ci.yml": "on: push\n", ".gitignore": "ran.log\n"})
    return d


def locked(repo, **kw):
    d = ruled(repo, **kw)
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    return d


def reapprove(repo, d, section, reason="物差しを直す"):
    """物差しの節を書き換え、block → 承認し直す（lock は承認した spec.md だけを受ける）。"""
    set_section(d, section)
    assert run(repo, "block", str(d), "--req", "R2", "--reason", reason, "--evidence", "x", "--no-rollback", "テスト").returncode == 0
    assert approve(repo, d).returncode == 0


def git(repo, *args):
    return subprocess.run([*GIT, *args], cwd=repo, capture_output=True, text=True, check=True).stdout


def handoff(repo, d):
    """dispatch → 実装役の commit（commit_files の後ではなく、渡した files を書いて commit）→ handoff。handoff の結果を返す。"""
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    r = subprocess.run([sys.executable, str(OVERNIGHT), "dispatch", str(d), "--task", "T2"], cwd=repo, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    implementer_ran(r.stdout.strip().splitlines()[-1])
    return env


def run_handoff(repo, d, env):
    git(repo, "add", "-A", "--", ".", ":(exclude)docs/specs")
    git(repo, "commit", "-q", "--allow-empty", "-m", "impl")
    return subprocess.run([sys.executable, str(OVERNIGHT), "handoff", str(d), "--task", "T2"], cwd=repo, capture_output=True, text=True, env=env)


def test_lint_requires_ruler_section(repo):
    d = existing_spec(repo, size="- 大きさ: M")
    assert run(repo, "lint", str(d)).returncode == 0
    text = (d / "spec.md").read_text(encoding="utf-8")
    (d / "spec.md").write_text(re.sub(r"## 物差し\n.*?(?=\n## )", "", text, flags=re.S), encoding="utf-8")
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "「## 物差し」の節が無い" in r.stdout
    (d / "spec.md").write_text(text, encoding="utf-8")
    set_section(d, "## 物差し\n- R1: なし（試作）\n")
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "R2 の行が無い" in r.stdout
    set_section(d, "## 物差し\n- R1: `python3 tests/accept_r1.py`\n- R2: なし（ブラウザ）\n")
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "`- 守る: <glob>` が 1 つも無い" in r.stdout
    set_section(d, SECTION)
    assert run(repo, "lint", str(d)).returncode == 0


def test_lock_refuses_passing_command(repo, monkeypatch):
    d = ruled(repo)
    commit_files(repo, {"impl.py": "pass\n"})  # 実装があるので、受入テストが HEAD で通る
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in r.stdout and "python3 tests/accept_r1.py" in r.stdout and "終了コード 0" in r.stdout
    assert "ruler" not in state(d)
    reapprove(repo, d, SECTION.replace("python3 tests/accept_r1.py", "no-such-command-for-ruler"))  # 承認していない節は lock が断るので、節を変えたら承認し直す
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in r.stdout and "no-such-command-for-ruler" in r.stdout and "起動できない" in r.stdout
    reapprove(repo, d, SECTION.replace("python3 tests/accept_r1.py", 'python3 -c "import time; time.sleep(30)"'))
    monkeypatch.setenv("SPEC_AUTOPILOT_REGRESSION_SEC", "1")
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in r.stdout and "終わらない" in r.stdout
    reapprove(repo, d, SECTION.replace("tests/accept_r*.py", "nothing-here/**"))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "nothing-here/**" in r.stdout and "1 つも無い" in r.stdout
    assert "ruler" not in state(d)


def test_lock_records_hashes(repo):
    d = ruled(repo)
    (repo / "tests" / "accept_r1.py").write_text(FAILING, encoding="utf-8")  # commit していない変更は断る
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "tests/accept_r1.py" in r.stdout and "commit していない" in r.stdout
    assert "ruler" not in state(d)
    git(repo, "checkout", "--", "tests/accept_r1.py")
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, r.stdout
    rec = state(d)["ruler"]
    assert rec["sha"] == head(repo) and len(rec["section_sha256"]) == 64
    assert rec["commands"] == {"R1": "python3 tests/accept_r1.py"}
    assert rec["files"] == {"tests/accept_r1.py": hashlib.sha256(ACCEPT.encode()).hexdigest(),
                            ".github/workflows/ci.yml": hashlib.sha256(b"on: push\n").hexdigest()}


def test_relock_only_after_reapproval(repo):
    d = locked(repo)
    before = state(d)["ruler"]
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "承認し直" in r.stdout
    assert state(d)["ruler"] == before
    commit_files(repo, {"impl.py": "pass\n", "tests/accept_r2.py": FAILING})  # R1 は通る。再 lock が R1 を回し直したら断られる
    reapprove(repo, d, SECTION.replace("- R2: なし（ブラウザで操作して確かめる）", "- R2: `python3 tests/accept_r2.py`"), "受入テストの誤り")
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, r.stdout
    assert "tests/accept_r2.py" in r.stdout  # 前の lock から変わった守るファイル
    rec = state(d)["ruler"]
    assert set(rec["commands"]) == {"R1", "R2"} and "tests/accept_r2.py" in rec["files"]
    assert [h["sha"] for h in rec["history"]] == [before["sha"]]


def test_changed_ruler_stops_handoff_and_check(repo):
    d = locked(repo)
    sha = state(d)["ruler"]["sha"]
    env = handoff(repo, d)
    (repo / "tests" / "accept_r1.py").write_text(FAILING.replace("1", "0"), encoding="utf-8")  # 期待値の書き換え
    (repo / ".github" / "workflows" / "ci.yml").unlink()
    (repo / ".github" / "workflows" / "extra.yml").write_text("on: push\n", encoding="utf-8")
    r = run_handoff(repo, d, env)
    assert r.returncode == 1
    assert f"git checkout {sha} -- tests/accept_r1.py" in r.stdout
    assert f"git checkout {sha} -- .github/workflows/ci.yml" in r.stdout
    assert "git rm .github/workflows/extra.yml" in r.stdout
    c = run(repo, "check", str(d))
    assert c.returncode == 1
    errors = [line for line in c.stdout.splitlines() if line.startswith("ERROR:")]
    assert errors and all("守るファイル" in line for line in errors)
    git(repo, "checkout", sha, "--", "tests/accept_r1.py", ".github/workflows/ci.yml")
    git(repo, "rm", "-q", ".github/workflows/extra.yml")
    git(repo, "commit", "-qm", "戻す")
    assert not [e for e in run(repo, "check", str(d)).stdout.splitlines() if "守るファイル" in e]


def test_check_runs_acceptance_commands(repo):
    d = locked(repo)
    r = run(repo, "check", str(d))
    assert r.returncode == 1
    assert "R1: 受入テスト `python3 tests/accept_r1.py` が終了コード 1 で終わった" in r.stdout and "missing impl.py" in r.stdout
    assert "green" not in state(d)["ruler"]
    commit_files(repo, {"impl.py": "pass\n"})
    (repo / "impl.py").write_text("changed\n", encoding="utf-8")  # commit していない tracked の変更があるときは回さない
    r = run(repo, "check", str(d))
    assert "commit していない tracked の変更" in r.stdout and "green" not in state(d)["ruler"]
    git(repo, "checkout", "--", "impl.py")
    r = run(repo, "check", str(d))
    assert "受入テスト" not in r.stdout
    assert state(d)["ruler"]["green"]["sha"] == head(repo)


def test_stop_hook_reads_green_only(repo):
    d = locked(repo)
    commit_files(repo, {"impl.py": "pass\n"})
    run(repo, "check", str(d))
    runs = (repo / "ran.log").read_text().count("ran")
    git(repo, "commit", "-q", "--allow-empty", "-m", "後の commit")  # green の HEAD から動いた
    out = stop_hook(repo).stdout
    assert json.loads(out)["decision"] == "block" and f"autopilot.py check {d}" in json.loads(out)["reason"]
    assert (repo / "ran.log").read_text().count("ran") == runs  # Stop hook は受入テストを回さない
    run(repo, "check", str(d))
    assert f"autopilot.py check {d}" not in (stop_hook(repo).stdout or "")


def test_check_requires_lock(repo):
    d = ruled(repo)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and f"受入テストを commit してから `autopilot.py lock {d}` を打つ" in r.stdout
    assert not (repo / "ran.log").exists()


def test_escape_hatches(repo):
    d = locked(repo)
    commit_files(repo, {"impl.py": "pass\n", "src/extra.py": "import sys\n\n@pytest.mark.skip\ndef test_a():\n    sys.exit(1)\n",
                        "legacy.py": "x = 2  # noqa: E501\n"})  # 起点の # noqa の行の書き換えと、sys.exit( は数えない
    r = run(repo, "check", str(d))
    assert "src/extra.py:3 に `pytest.mark.skip` が増えた" in r.stdout and "逃げ道の許可" in r.stdout
    assert "legacy.py" not in r.stdout and "xit(" not in r.stdout
    set_section(d, SECTION.replace("逃げ道の許可: なし", "逃げ道の許可: src/extra.py（テストの例）"))
    r = run(repo, "check", str(d))
    assert "src/extra.py" not in r.stdout


def test_spec_without_ruler_unchanged(repo):
    d = approved(repo)
    text = (d / "spec.md").read_text(encoding="utf-8")
    (d / "spec.md").write_text(re.sub(r"## 物差し\n.*?(?=\n## )", "", text, flags=re.S), encoding="utf-8")  # この版より前に承認した spec
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import building  # noqa: E402
    s = state(d)
    s["spec_sha256"] = building.sha(d)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    make_done(repo, d)  # handoff と review も、節の無い spec は今のまま通る
    (repo / "skipped.py").write_text("@pytest.mark.skip\n", encoding="utf-8")
    git(repo, "add", "skipped.py")
    git(repo, "commit", "-qm", "逃げ道の形も、節の無い spec は見ない")
    r = run(repo, "check", str(d))
    assert "ruler" not in state(d)
    assert "受入テスト" not in r.stdout and "守るファイル" not in r.stdout and "逃げ道" not in r.stdout


def test_glob_added_by_reapproval_needs_relock(repo):
    d = locked(repo)
    reapprove(repo, d, SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py、.github/workflows/**、src/**"), "守るを足す")
    commit_files(repo, {"impl.py": "pass\n", "src/board.js": "changed\n"})  # 足した glob に当たるファイルを lock し直さずに変える
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and f"物差しが lock の後に変わった。`autopilot.py lock {d}` を打ち直す" in r.stdout
    assert "受入テスト `" not in r.stdout and "green" not in state(d)["ruler"]  # 受入テストを回さない
    assert run(repo, "lock", str(d)).returncode == 0
    assert "src/board.js" in state(d)["ruler"]["files"] and not [e for e in run(repo, "check", str(d)).stdout.splitlines() if "lock の後" in e]


def test_glob_added_by_reapproval_stops_handoff_until_relock(repo):
    d = locked(repo)
    reapprove(repo, d, SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py、.github/workflows/**、src/**"), "守るを足す")
    env = handoff(repo, d)
    (d / "tasks.md").write_text("- [ ] T1: 受入テスト [R1]\n- [x] T2: 実装 [R2]\n", encoding="utf-8")
    (repo / "src").mkdir(exist_ok=True)
    (repo / "src" / "board.js").write_text("changed\n", encoding="utf-8")  # 足した glob に当たるファイルを lock し直さずに書き換える
    r = run_handoff(repo, d, env)
    assert r.returncode == 1 and f"物差しが lock の後に変わった。`autopilot.py lock {d}` を打ち直す" in r.stdout


def test_untracked_impl_is_not_green(repo):
    d = locked(repo)
    runs = (repo / "ran.log").read_text().count("ran")  # lock が回した分
    (repo / "impl.py").write_text("pass\n", encoding="utf-8")  # add も commit もしていない実装（HEAD には無い）
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "commit していない未追跡のファイルがある（impl.py）" in r.stdout and "commit してから打つ" in r.stdout
    assert "green" not in state(d)["ruler"] and (repo / "ran.log").read_text().count("ran") == runs  # 受入テストを回さない
    git(repo, "add", "impl.py")
    git(repo, "commit", "-qm", "実装")
    assert "未追跡" not in run(repo, "check", str(d)).stdout
    assert state(d)["ruler"]["green"]["sha"] == head(repo)


def test_head_moving_during_acceptance_is_not_green(repo):
    accept = ("import pathlib, subprocess, sys\nif not pathlib.Path('impl.py').exists():\n    sys.exit(1)\n"
              "if pathlib.Path('commit_during').exists():\n"
              "    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '--allow-empty', '-m', 'during'], check=True)\n")
    d = ruled(repo, commit=False)
    commit_files(repo, {"tests/accept_r1.py": accept, ".github/workflows/ci.yml": "on: push\n"})
    assert run(repo, "lock", str(d)).returncode == 0
    commit_files(repo, {"impl.py": "pass\n", "commit_during": "x\n"})
    r = run(repo, "check", str(d))
    assert "通ったことを記録しない" in r.stdout and "green" not in state(d)["ruler"]


def test_unapproved_section_edit_says_restore_not_relock(repo):
    """承認し直さずに物差しの節を書き換えた（守る glob を外した）。lock は断るので、check は spec.md を戻す案内を出し、打ち直しを言わない。"""
    d = locked(repo)
    original = (d / "spec.md").read_text(encoding="utf-8")
    set_section(d, SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py"))
    c = run(repo, "check", str(d))
    assert c.returncode == 1 and "spec.md の物差しの節を承認の時点に戻す" in c.stdout
    assert "打ち直す" not in c.stdout
    assert run(repo, "lock", str(d)).returncode == 1
    (d / "spec.md").write_text(original, encoding="utf-8")
    assert not [e for e in run(repo, "check", str(d)).stdout.splitlines() if "物差し" in e]


def test_edit_after_reapproval_says_restore_and_lock_refuses(repo):
    """承認し直した後、lock の前にさらに節を書き換えた。承認していない節を lock させず、戻す案内を出す。"""
    d = locked(repo)
    approved_section = SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py、.github/workflows/**、src/**")
    reapprove(repo, d, approved_section, "守るを足す")
    set_section(d, SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py"))  # 承認の後に glob を外す
    c = run(repo, "check", str(d))
    assert c.returncode == 1 and "spec.md の物差しの節を承認の時点に戻す" in c.stdout and "打ち直す" not in c.stdout
    before = state(d)["ruler"]
    assert run(repo, "lock", str(d)).returncode == 1 and state(d)["ruler"] == before
    set_section(d, approved_section)
    assert f"`autopilot.py lock {d}` を打ち直す" in run(repo, "check", str(d)).stdout
    assert run(repo, "lock", str(d)).returncode == 0


def test_escape_permit_changed_by_reapproval_stops_until_relock(repo):
    """承認し直しで逃げ道の許可だけを変え、lock し直さずに handoff・check。handoff は rc 1、check は物差しの ERROR だけを返す。"""
    d = locked(repo)
    reapprove(repo, d, SECTION.replace("- 逃げ道の許可: なし", "- 逃げ道の許可: src/**（生成物）"), "逃げ道の許可を変える")
    env = handoff(repo, d)
    (d / "tasks.md").write_text("- [ ] T1: 受入テスト [R1]\n- [x] T2: 実装 [R2]\n", encoding="utf-8")
    (repo / "impl.py").write_text("pass\n", encoding="utf-8")
    r = run_handoff(repo, d, env)
    assert r.returncode == 1 and f"物差しが lock の後に変わった。`autopilot.py lock {d}` を打ち直す" in r.stdout
    c = run(repo, "check", str(d))
    errors = [line for line in c.stdout.splitlines() if line.startswith("ERROR:")]
    assert c.returncode == 1 and errors == [f"ERROR: 物差しが lock の後に変わった。`autopilot.py lock {d}` を打ち直す"]


def test_first_lock_refuses_unapproved_section(repo):
    """承認して T1 を commit した後、最初の lock の前に守る glob を外して lock を打つ。lock は承認していない節を記録しない。
    spec.md を承認の時点に戻せば、check は lock を求め、lock は承認した glob を記録する（抜けられる）。"""
    d = ruled(repo)
    original = (d / "spec.md").read_text(encoding="utf-8")
    set_section(d, SECTION.replace("- 守る: tests/accept_r*.py、.github/workflows/**", "- 守る: tests/accept_r*.py"))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "承認していない物差しは lock しない" in r.stdout
    assert "ruler" not in state(d)
    (d / "spec.md").write_text(original, encoding="utf-8")
    c = run(repo, "check", str(d))
    assert "承認の時点に戻す" not in c.stdout and f"`autopilot.py lock {d}` を打つ" in c.stdout
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, r.stdout
    assert state(d)["ruler"]["globs"] == ["tests/accept_r*.py", ".github/workflows/**"]
