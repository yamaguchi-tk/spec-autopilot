"""said.py（このセッションの人の発言の原文を repo の外のファイルに書く）。transcript・記録は一時に作る。"""
import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SAID = SCRIPTS / "said.py"
SESSION = "s1"

HUMAN = {"origin": {"kind": "human"}}


def user(text, **extra):
    return {"type": "user", "message": {"role": "user", "content": text}, **extra}


@pytest.fixture
def env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(home))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude-config"))
    repo = tmp_path / "repo"
    spec = repo / "docs" / "specs" / "2026-11-29-demo"
    spec.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    return {"home": home, "repo": repo, "spec": spec, "transcript": tmp_path / "t.jsonl"}


def record(env, transcript=True, session=SESSION):
    """UserPromptSubmit hook が書く、人の最後の発言の記録。"""
    f = env["home"] / "sessions" / f"{session}.prompt.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"at": 1.0, "session_id": session, "transcript_path": str(env["transcript"]) if transcript else None}), encoding="utf-8")


def transcript(env, rows):
    env["transcript"].write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def run(env):
    return subprocess.run([sys.executable, str(SAID), str(env["spec"])], capture_output=True, text=True, cwd=env["repo"])


def said_file(env, session=SESSION):
    return env["home"] / "said" / f"2026-11-29-demo.{session}.md"


def test_writes_only_origin_human_prompts_verbatim_in_order_outside_the_repo(env):
    queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "途中で足した条件\n2 行目", **HUMAN}}
    transcript(env, [
        user("チームの誰でも使えるようにしたい", **HUMAN),
        user("<task-notification>agent の報告</task-notification>", origin={"kind": "task-notification"}),
        user("origin の無い行の本文"),
        user("subagent の発言", isSidechain=True, **HUMAN),
        user("Stop hook feedback: 続けて", isMeta=True, **HUMAN),
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "結果"}]}, **HUMAN},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "assistant の返事"}]}},
        user([{"type": "text", "text": "ブロックで "}, {"type": "text", "text": "来た発言"}], **HUMAN),
        queued,
    ])
    record(env)
    r = run(env)
    assert r.returncode == 0, r.stderr
    path = Path(r.stdout.strip().split()[-1])
    assert path == said_file(env)
    assert env["repo"] not in path.parents
    body = path.read_text(encoding="utf-8")
    assert body.index("チームの誰でも使えるようにしたい") < body.index("ブロックで 来た発言") < body.index("途中で足した条件\n2 行目")
    for dropped in ("agent の報告", "origin の無い行の本文", "subagent の発言", "Stop hook feedback", "結果", "assistant の返事"):
        assert dropped not in body


def test_prints_reason_and_rc0_without_a_file_when_there_is_no_prompt_record(env):
    transcript(env, [user("発言", **HUMAN)])
    r = run(env)
    assert r.returncode == 0 and r.stdout.strip() and "Traceback" not in r.stderr
    assert not said_file(env).exists()


def test_prints_reason_and_rc0_without_a_file_when_the_record_has_no_transcript_path(env):
    record(env, transcript=False)
    r = run(env)
    assert r.returncode == 0 and r.stdout.strip() and "Traceback" not in r.stderr
    assert not said_file(env).exists()


def test_prints_reason_and_rc0_for_a_transcript_without_origin_such_as_headless(env):
    transcript(env, [user("headless の発言"), {"type": "assistant", "message": {"role": "assistant", "content": "返事"}}])
    record(env)
    r = run(env)
    assert r.returncode == 0 and "origin" in r.stdout and "Traceback" not in r.stderr
    assert not said_file(env).exists()


@pytest.mark.parametrize("kind", ["missing", "directory"])
def test_prints_reason_and_rc0_when_the_transcript_cannot_be_read(env, kind):
    if kind == "directory":
        env["transcript"].mkdir()
    record(env)
    r = run(env)
    assert r.returncode == 0 and r.stdout.strip() and "Traceback" not in r.stderr
    assert not said_file(env).exists()


def test_a_broken_line_without_origin_is_skipped_and_the_rest_is_kept(env):
    env["transcript"].write_text(json.dumps(user("前の発言", **HUMAN), ensure_ascii=False) + "\n{壊れた行\n" + json.dumps(user("後の発言", **HUMAN), ensure_ascii=False) + "\n", encoding="utf-8")
    record(env)
    assert run(env).returncode == 0
    body = said_file(env).read_text(encoding="utf-8")
    assert "前の発言" in body and "後の発言" in body


@pytest.mark.parametrize("message", ["文字列の message", ["配列の message"], 5, None])
def test_a_human_row_whose_message_is_not_a_dict_is_skipped_without_a_traceback(env, message):
    transcript(env, [user("前の発言", **HUMAN), {"type": "user", "message": message, **HUMAN}, user("後の発言", **HUMAN)])
    record(env)
    r = run(env)
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stderr
    body = said_file(env).read_text(encoding="utf-8")
    assert "前の発言" in body and "後の発言" in body


BROKEN = '{"type": "user", "origin": {"kind": "human"}, "message": {"content": "壊れた人の発言'


@pytest.mark.parametrize("with_good_rows", [True, False])
def test_a_broken_line_with_origin_is_reported_with_its_count_and_the_rest_is_kept(env, with_good_rows):
    good = json.dumps(user("無事な発言", **HUMAN), ensure_ascii=False) + "\n"
    env["transcript"].write_text((good if with_good_rows else json.dumps(user("origin の無い行"), ensure_ascii=False) + "\n") + BROKEN + "\n" + BROKEN + "\n", encoding="utf-8")
    record(env)
    r = run(env)
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stderr
    assert "壊れた行 2 本" in r.stdout + r.stderr
    if with_good_rows:
        assert "無事な発言" in said_file(env).read_text(encoding="utf-8")
        assert str(said_file(env)) in r.stdout
    else:
        assert not said_file(env).exists()


def test_the_output_has_no_broken_line_note_when_every_line_is_readable(env):
    transcript(env, [user("発言", **HUMAN)])
    record(env)
    assert "壊れた" not in run(env).stdout


def test_a_queued_command_prompt_given_as_blocks_is_read(env):
    transcript(env, [{"type": "attachment", "attachment": {"type": "queued_command", "prompt": [{"type": "text", "text": "ブロックで "}, {"type": "text", "text": "送った発言"}], **HUMAN}}])
    record(env)
    assert run(env).returncode == 0
    assert "ブロックで 送った発言" in said_file(env).read_text(encoding="utf-8")


def test_sessions_with_the_same_spec_dir_name_write_different_files(env, monkeypatch):
    other = env["transcript"].with_name("t2.jsonl")
    transcript(env, [user("セッション 1 の発言", **HUMAN)])
    other.write_text(json.dumps(user("セッション 2 の発言", **HUMAN), ensure_ascii=False) + "\n", encoding="utf-8")
    record(env)
    f = env["home"] / "sessions" / "s2.prompt.json"
    f.write_text(json.dumps({"at": 1.0, "session_id": "s2", "transcript_path": str(other)}), encoding="utf-8")
    run(env)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s2")
    run(env)
    assert said_file(env).parent.joinpath(said_file(env).name).read_text(encoding="utf-8").count("セッション 1 の発言") == 1
    assert "セッション 2 の発言" in said_file(env, "s2").read_text(encoding="utf-8")
    assert "セッション 2 の発言" not in said_file(env).read_text(encoding="utf-8")


def test_a_second_run_rewrites_the_file_from_the_transcript_at_that_time(env):
    transcript(env, [user("最初の発言", **HUMAN)])
    record(env)
    run(env)
    transcript(env, [user("最初の発言", **HUMAN), user("あとから足した発言", **HUMAN)])
    run(env)
    body = said_file(env).read_text(encoding="utf-8")
    assert "最初の発言" in body and "あとから足した発言" in body
    transcript(env, [user("置き換えた発言", **HUMAN)])
    run(env)
    body = said_file(env).read_text(encoding="utf-8")
    assert "置き換えた発言" in body and "最初の発言" not in body


def test_concurrent_runs_leave_one_complete_file_and_no_temp_files(env):
    transcript(env, [user(f"発言 {i}", **HUMAN) for i in range(200)])
    record(env)
    procs = [subprocess.Popen([sys.executable, str(SAID), str(env["spec"])], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=env["repo"]) for _ in range(6)]
    assert all(p.wait() == 0 for p in procs)
    body = said_file(env).read_text(encoding="utf-8")
    assert all(f"発言 {i}\n" in body for i in range(200))
    assert [p.name for p in said_file(env).parent.iterdir()] == [said_file(env).name]


def test_said_imports_autopilot_and_autopilot_does_not_import_said():
    def imported(name):
        t = ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))
        return {a.name.split(".")[0] for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names} | \
            {n.module.split(".")[0] for n in ast.walk(t) if isinstance(n, ast.ImportFrom) and n.module}
    assert "autopilot" in imported("said.py")
    assert not any("said" in imported(p.name) for p in SCRIPTS.glob("*.py"))


def move_to_project(env, project, session=SESSION):
    """EnterWorktree で移った後の置き場（設定の置き場の projects/<project>/<session>.jsonl）へ transcript を移す。記録は古いまま。"""
    dest = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / project / f"{session}.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    env["transcript"].rename(dest)
    return dest


def test_reads_the_transcript_moved_to_another_project_directory_by_the_session_id(env):
    transcript(env, [user("移った後の発言", **HUMAN)])
    record(env)
    move_to_project(env, "-moved-worktree")
    r = run(env)
    assert r.returncode == 0 and "読めない" not in r.stdout, r.stdout
    assert "移った後の発言" in said_file(env).read_text(encoding="utf-8")


@pytest.mark.parametrize("found", ["none", "two", "other-session-only"])
def test_does_not_read_a_transcript_unless_exactly_one_has_the_session_id(env, found):
    transcript(env, [user("発言", **HUMAN)])
    record(env)
    if found == "two":
        move_to_project(env, "-first")
        second = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "-second" / f"{SESSION}.jsonl"
        second.parent.mkdir(parents=True)
        second.write_text("{}\n", encoding="utf-8")
    elif found == "other-session-only":
        move_to_project(env, "-other", session="s2")
    else:
        env["transcript"].unlink()
    r = run(env)
    assert r.returncode == 0 and "said: 人の発言を読めない（transcript を読めない: FileNotFoundError）" in r.stdout, r.stdout
    assert not said_file(env).exists()
