"""照合の ERROR の文が、照合に使った commit の sha と起点の種類（init の時点か、依る spec の先端か）を言うことを、入口から通して確かめる。
sha は固定の値で比べず、語と state.json の start の先頭 12 字で見る。"""
import subprocess
import time

from test_autopilot import GOOD_SPEC, commit_files, existing_spec, head, repo, run, state  # noqa: F401
from test_lineup import GIT, dependent, line, queue, set_phase, spec

NO_SUCH_NAME = "- 変える: `src/board.js:12`（`noSuchName`）\n"
NEW_REPO_PREMISE = "- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）"
LATER_PREMISE = "- 前提: 盤面は src/lines.js だけが持つ\n  - path: src/lines.js:1"


def start_after(repo, a):
    """a に着手し、a の実装を commit して done にし、next で a に依る spec の着手を試みる。"""
    assert line(repo, "next").returncode == 0 and state(a)["phase"] == "building"
    commit_files(repo, {"lib.js": "// a\n"})
    set_phase(a, phase="done", done_at=time.time())
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    return r


def test_next_names_the_dependency_tip_when_a_changed_name_is_not_there(repo):
    a, b = dependent(repo, impact=NO_SUCH_NAME)
    queue(repo, a, b)
    start_after(repo, a)
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and "noSuchName" in reason, reason
    assert "照合の起点の commit " + head(repo)[:12] in reason and "依る spec の先端" in reason, reason
    assert "init の時点" not in reason, reason


def test_lint_names_the_init_commit_when_a_changed_name_is_not_there(repo):
    d = existing_spec(repo, size="- 大きさ: M", impact="- 変える: `src/board.js:12`（`noSuchName`）\n")
    r = run(repo, "lint", str(d))
    assert r.returncode == 1
    assert "noSuchName" in r.stdout and "照合の起点の commit " + state(d)["start"][:12] in r.stdout, r.stdout
    assert "init の時点" in r.stdout and "依る spec の先端" not in r.stdout, r.stdout


def test_lint_of_a_dependent_spec_blocked_before_its_start_names_the_init_commit(repo):
    """依る spec を持つ spec でも、着手の前に block されたとき start は init の時点のまま。起点の種類は `- 依る spec:` の行の有無では決まらない。"""
    a, b = dependent(repo)
    queue(repo, a, b)
    (b / "spec.md").write_text((b / "spec.md").read_text(encoding="utf-8").replace("`src/lines.js:1`（`countLines`）", "`src/board.js:12`（`noSuchName`）"),
                               encoding="utf-8")  # 承認の後の変更
    start_after(repo, a)
    assert state(b)["phase"] == "blocked" and "承認の後" in state(b)["blocked"]["reason"]
    r = run(repo, "lint", str(b))
    assert r.returncode == 1
    assert "noSuchName" in r.stdout and "照合の起点の commit " + state(b)["start"][:12] in r.stdout, r.stdout
    assert "init の時点" in r.stdout and "依る spec の先端" not in r.stdout, r.stdout


def test_next_names_the_dependency_tip_for_a_premise_path_in_a_new_repo(repo):
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "c0"], cwd=repo, check=True)
    a = spec(repo, "a")
    b = spec(repo, "b", after=a, size="M", text=GOOD_SPEC.replace(NEW_REPO_PREMISE, LATER_PREMISE))
    queue(repo, a, b)
    start_after(repo, a)
    reason = state(b)["blocked"]["reason"]
    assert state(b)["phase"] == "blocked" and "src/lines.js" in reason, reason
    assert "照合の起点の commit " + head(repo)[:12] in reason and "依る spec の先端" in reason, reason
    assert "init の時点" not in reason, reason


def test_origin_kind_reads_init_start_and_treats_a_missing_field_as_init(repo):
    import premises
    d = existing_spec(repo, size="- 大きさ: M")
    s = state(d)
    assert s["init_start"] == s["start"] and premises.origin_kind(s) == "init の時点"
    assert premises.origin_kind({**s, "start": "b" * 40}) == "依る spec の先端"
    del s["init_start"]
    assert premises.origin_kind({**s, "start": "b" * 40}) == "init の時点"
