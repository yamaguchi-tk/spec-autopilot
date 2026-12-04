"""評価の後・handoff を閉じた後の変更の検査が、ファイルの移動（rename）で移動元の消えたことを見落とさない。"""
import ast
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import overnight  # noqa: E402
import stages  # noqa: E402

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


def commit(root, msg="x"):
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-qm", msg], cwd=root, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def moved(tmp_path, dest):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "main.tf").write_text('resource "x" "a" {}\n', encoding="utf-8")
    a = commit(tmp_path)
    (tmp_path / dest).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "mv", "main.tf", dest], cwd=tmp_path, check=True)
    return a, commit(tmp_path, "mv")


def test_moving_code_into_tests_is_counted(tmp_path):
    a, b = moved(tmp_path, "tests/main.tf")
    assert not stages.only_tests_and_docs(tmp_path, a, b)


def test_moving_code_into_the_spec_after_the_close_is_refused(tmp_path):
    a, b = moved(tmp_path, "docs/specs/2026-12-03-x/main.tf")
    assert overnight.after_close_errors(tmp_path, a, b)


def ignored_submodule(tmp_path):
    """.gitmodules で ignore = all にした submodule の指す commit を変える 2 つの commit。"""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitmodules").write_text('[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n\tignore = all\n', encoding="utf-8")
    subprocess.run(["git", "add", ".gitmodules"], cwd=tmp_path, check=True)
    subprocess.run(["git", "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},sub"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "a"], cwd=tmp_path, check=True)
    a = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "update-index", "--cacheinfo", f"160000,{'2' * 40},sub"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "b"], cwd=tmp_path, check=True)
    b = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.strip()
    return a, b


def test_an_ignored_submodule_change_is_counted_after_the_review(tmp_path):
    a, b = ignored_submodule(tmp_path)
    assert not stages.only_tests_and_docs(tmp_path, a, b)


def test_an_ignored_submodule_change_after_the_close_is_refused(tmp_path):
    a, b = ignored_submodule(tmp_path)
    assert overnight.after_close_errors(tmp_path, a, b)


def test_the_carry_and_evidence_gates_count_an_ignored_submodule_change(tmp_path):
    import carry
    a, b = ignored_submodule(tmp_path)  # HEAD は b
    assert not carry.same_outside(tmp_path, a)
    assert not stages.same_outside_as(tmp_path, a, b)


def git_items(node):
    """git の diff・status を呼ぶなら、その引数の並び（helper の呼び出し・`["git", ...]` の list・引数の tuple）。違えば None。"""
    helpers = {"git", "git_out", "git_lines", "run_git"}
    if isinstance(node, ast.Call):
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        items = [*node.args, *(x for a in node.args if isinstance(a, ast.List) for x in a.elts)]
        words = {x.value for x in items if isinstance(x, ast.Constant)}
        return items if (name in helpers or "git" in name) and words & {"diff", "status"} else None
    if isinstance(node, (ast.List, ast.Tuple)):
        words = {x.value for x in node.elts if isinstance(x, ast.Constant)}
        flagged = "git" in words or any(isinstance(w, str) and w.startswith("-") for w in words)
        return node.elts if words & {"diff", "status"} and flagged else None
    return None


def test_a_private_git_helper_is_counted():
    """`_git` のような名前の helper の diff も、GATE_DIFF を付けるかを数える。"""
    node = ast.parse('_git(root, "diff", "--name-only", a, b)').body[0].value
    assert git_items(node) is not None


def test_every_gate_diff_uses_the_shared_flags():
    """git diff・status は（名前・差分の有無・戻しのパッチのどれでも）、どれも移動と submodule を見落とさない共通のフラグを付ける。
    git を呼ぶ helper の呼び出しは、フラグの有無によらず拾う。受けるのは carry・stages の GATE_DIFF だけ。"""
    import carry
    assert carry.GATE_DIFF == ("--no-renames", "--ignore-submodules=none")
    plugin = Path(stages.__file__).resolve().parents[1]
    seen, missing = 0, []
    for p in [*plugin.glob("scripts/*.py"), *plugin.glob("hooks/*.py")]:
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            items = git_items(node)
            if items is None:
                continue
            seen += 1
            if not any(isinstance(x, ast.Starred) and ast.unparse(x.value) in ("carry.GATE_DIFF", "stages.GATE_DIFF", "GATE_DIFF")
                       for x in items):
                missing.append(f"{p.name}:{node.lineno}")
    assert seen >= 12 and missing == []

DECL = {"paths": set(), "names": set(), "callers": set(), "inputs": set(), "others": set()}


def test_the_size_counts_code_moved_into_tests(tmp_path):
    import autopilot
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    a = commit(tmp_path)
    (tmp_path / "tests").mkdir()
    subprocess.run(["git", "mv", "app.py", "tests/app.py"], cwd=tmp_path, check=True)
    b = commit(tmp_path, "mv")
    assert autopilot.diff_size(tmp_path, a, b, DECL)[1]["変える"] == 2  # 移動元と、ファイル名がテストの形でない移動先


def test_the_size_counts_an_ignored_submodule_change(tmp_path):
    import autopilot
    a, b = ignored_submodule(tmp_path)
    assert autopilot.diff_size(tmp_path, a, b, DECL)[1]["変える"] == 1


def staged_submodule(tmp_path):
    a, _ = ignored_submodule(tmp_path)
    subprocess.run(["git", "update-index", "--cacheinfo", f"160000,{'3' * 40},sub"], cwd=tmp_path, check=True)


def test_uncommitted_code_counts_a_staged_ignored_submodule_change(tmp_path):
    import review_rules
    staged_submodule(tmp_path)
    assert review_rules.dirty_code(tmp_path) == ["sub"]


def test_uncommitted_code_names_the_destination_of_a_staged_move(tmp_path):
    import review_rules
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "docs/specs/x").mkdir(parents=True)
    (tmp_path / "docs/specs/x/a.py").write_text("x = 1\n", encoding="utf-8")
    commit(tmp_path)
    (tmp_path / "src").mkdir()
    subprocess.run(["git", "mv", "docs/specs/x/a.py", "src/a.py"], cwd=tmp_path, check=True)
    assert review_rules.dirty_code(tmp_path) == ["src/a.py"]


def test_the_spec_commit_before_a_rebase_skips_a_staged_ignored_submodule_change(tmp_path):
    import lineup
    staged_submodule(tmp_path)
    (tmp_path / "docs/specs/x").mkdir(parents=True)
    (tmp_path / "docs/specs/x/spec.md").write_text("a\n", encoding="utf-8")
    subprocess.run(["git", "add", "docs"], cwd=tmp_path, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout
    assert lineup.commit_spec_changes(tmp_path) is None
    assert subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout == head


def test_the_regression_snapshot_sees_a_staged_ignored_submodule_change(tmp_path):
    import regression
    a, _ = ignored_submodule(tmp_path)
    before = regression.snapshot(tmp_path)
    subprocess.run(["git", "update-index", "--cacheinfo", f"160000,{'3' * 40},sub"], cwd=tmp_path, check=True)
    assert regression.snapshot(tmp_path) != before


def submodule_with(tmp_path, change):
    sub = tmp_path / "sub"
    sub.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=sub, check=True)
    (sub / "a.txt").write_text("a\n", encoding="utf-8")
    commit(sub)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "sub"], cwd=tmp_path, check=True)
    commit(tmp_path)
    change(sub)


def test_ignored_output_inside_a_submodule_is_not_uncommitted_code(tmp_path):
    """submodule の中のビルドの出力は、submodule の .gitignore で除く（除いたものは数えない）。"""
    import review_rules

    def build(sub):
        (sub / ".gitignore").write_text("build.out\n", encoding="utf-8")
        commit(sub)
        (sub / "build.out").write_text("x\n", encoding="utf-8")
    submodule_with(tmp_path, build)
    subprocess.run(["git", "add", "sub"], cwd=tmp_path, check=True)
    commit(tmp_path)
    assert review_rules.dirty_code(tmp_path) == []


def test_a_new_file_inside_a_submodule_is_uncommitted_code(tmp_path):
    """submodule の中で新しく作って commit していないファイルは PR に入らないので数える。"""
    import review_rules
    submodule_with(tmp_path, lambda sub: (sub / "new.py").write_text("x\n", encoding="utf-8"))
    assert review_rules.dirty_code(tmp_path) == ["sub"]


def test_a_tracked_change_inside_a_submodule_is_uncommitted_code(tmp_path):
    """submodule の中の追跡済みのファイルの変更は、commit しないと PR に入らないので数える。"""
    import review_rules
    submodule_with(tmp_path, lambda sub: (sub / "a.txt").write_text("b\n", encoding="utf-8"))
    assert review_rules.dirty_code(tmp_path) == ["sub"]


def test_the_uncommitted_message_names_how_to_exclude_files_inside_a_submodule(tmp_path):
    """submodule の中の変更で止まったときは、中のファイルを commit するか submodule 側で除くと名指しする。"""
    import review_rules
    submodule_with(tmp_path, lambda sub: (sub / "new.py").write_text("x\n", encoding="utf-8"))
    (tmp_path / "b.py").write_text("x\n", encoding="utf-8")
    msg = review_rules.dirty_message(tmp_path, review_rules.dirty_code(tmp_path))
    assert msg.startswith("commit していないコードがある: ") and "b.py" in msg
    assert "submodule の中（sub）" in msg and ".gitignore" in msg
    assert "submodule" not in review_rules.dirty_message(tmp_path, ["b.py"])


def test_the_spec_commit_before_a_rebase_names_the_failed_git_step_and_prints_its_stderr(tmp_path, capsys):
    """Issue 249 の診断: docs/specs の変更を commit できないとき、理由に失敗した git のサブコマンドと終了コードを書き、git の stderr を標準エラーに出す。
    stderr は手元のパスを含みうるので、理由（state に入る）には入れない。"""
    import lineup
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "docs/specs/x").mkdir(parents=True)
    (tmp_path / "docs/specs/x/spec.md").write_text("a\n", encoding="utf-8")
    commit(tmp_path)
    for k, v in (("user.name", "t"), ("user.email", "t@t"), ("commit.gpgsign", "false")):  # CI の runner には git の identity が無い（hook より先に落ちないように）
        subprocess.run(["git", "config", k, v], cwd=tmp_path, check=True)
    (tmp_path / "docs/specs/x/spec.md").write_text("b\n", encoding="utf-8")
    hook = tmp_path / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\necho hook-marker-249 >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    err = lineup.commit_spec_changes(tmp_path)
    assert err == "載せ替えの前に docs/specs の変更を commit できない（git commit の終了コード 1）"
    assert "hook-marker-249" in capsys.readouterr().err


def head_of(root):
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def spec_repo(tmp_path):
    """submodule を持ち、docs/specs/x/spec.md を commit した repo。"""
    submodule_with(tmp_path, lambda sub: None)
    d = tmp_path / "docs/specs/x"
    d.mkdir(parents=True)
    (d / "spec.md").write_text("a\n", encoding="utf-8")
    commit(tmp_path, "spec")
    return d


def dirty_submodule(tmp_path):
    """docs/specs の変更と、submodule の中の未追跡のファイル・追跡済みのファイルの変更。"""
    (tmp_path / "docs/specs/x/spec.md").write_text("b\n", encoding="utf-8")
    (tmp_path / "sub/build.out").write_text("x\n", encoding="utf-8")
    (tmp_path / "sub/a.txt").write_text("changed\n", encoding="utf-8")


@pytest.fixture
def git_identity(monkeypatch):
    """CI の runner には git の identity が無い。製品コードの git commit（-c の指定なし）が通るよう環境変数で与える。"""
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.com")


def test_the_spec_commit_ignores_a_dirty_worktree_inside_a_submodule(tmp_path, git_identity):
    """R1: submodule の中の未追跡・追跡済みの変更があっても、docs/specs の変更は 1 つの commit になる。"""
    import lineup
    spec_repo(tmp_path)
    before = head_of(tmp_path)
    dirty_submodule(tmp_path)
    assert lineup.commit_spec_changes(tmp_path) is None
    assert head_of(tmp_path) != before
    changed = subprocess.run(["git", "show", "--name-only", "--format=", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.split()
    assert changed == ["docs/specs/x/spec.md"]


def test_put_on_goes_over_a_dependency_with_a_dirty_submodule(tmp_path, git_identity):
    """R1: 載せ替え（put_on）が、submodule の中の汚れで落ちない。"""
    import lineup
    d = spec_repo(tmp_path)
    subprocess.run(["git", "checkout", "-q", "-b", "side"], cwd=tmp_path, check=True)
    (tmp_path / "other.txt").write_text("o\n", encoding="utf-8")
    base = commit(tmp_path, "base")
    subprocess.run(["git", "checkout", "-q", "-"], cwd=tmp_path, check=True)
    dirty_submodule(tmp_path)
    assert lineup.put_on(d, base) is None
    subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=tmp_path, check=True)


def test_the_spec_commit_skips_when_the_submodule_points_to_another_commit_in_the_worktree(tmp_path):
    """R2: submodule の中で commit して指す commit を動かした（add しない）ときは、commit を見送る。"""
    import lineup
    spec_repo(tmp_path)
    (tmp_path / "sub/a.txt").write_text("moved\n", encoding="utf-8")
    commit(tmp_path / "sub", "move")
    (tmp_path / "docs/specs/x/spec.md").write_text("b\n", encoding="utf-8")
    before = head_of(tmp_path)
    assert lineup.commit_spec_changes(tmp_path) is None
    assert head_of(tmp_path) == before


def test_the_regression_snapshot_ignores_an_untracked_file_inside_a_submodule(tmp_path):
    """R3: submodule の中の未追跡のファイルだけでは、snapshot は変わらない。"""
    import regression
    spec_repo(tmp_path)
    before = regression.snapshot(tmp_path)
    (tmp_path / "sub/build.out").write_text("x\n", encoding="utf-8")
    assert regression.snapshot(tmp_path) == before


def test_attach_records_a_regression_run_that_leaves_an_untracked_file_in_a_submodule(tmp_path):
    """R3: 回帰テストが submodule の中に未追跡のファイルを作っても、attach は記録を足す。"""
    import json
    import regression
    import shlex
    d = spec_repo(tmp_path)
    sha = head_of(tmp_path)
    cmd = f"{shlex.quote(sys.executable)} -c \"open('sub/build.out', 'w').close()\""
    (d / "spec.md").write_text(f"# x\n\n## 影響範囲\n- 回帰テスト: {cmd}\n", encoding="utf-8")
    (d / "state.json").write_text(json.dumps({"handoffs": [{"at": 1, "tip": sha}]}), encoding="utf-8")
    regression.attach(d, tmp_path, sha, 1)
    assert (tmp_path / "sub/build.out").exists()
    assert json.loads((d / "state.json").read_text(encoding="utf-8"))["handoffs"][0]["regression"]["exit"] == 0


def test_the_regression_snapshot_sees_a_tracked_change_inside_a_submodule(tmp_path):
    """R4: submodule の中の追跡済みのファイルの変更で、snapshot は変わる。"""
    import regression
    spec_repo(tmp_path)
    before = regression.snapshot(tmp_path)
    (tmp_path / "sub/a.txt").write_text("changed\n", encoding="utf-8")
    assert regression.snapshot(tmp_path) != before


def test_the_regression_snapshot_sees_a_submodule_moved_to_another_commit_in_the_worktree(tmp_path):
    """R4: submodule の指す commit が動いたときも、snapshot は変わる。"""
    import regression
    spec_repo(tmp_path)
    before = regression.snapshot(tmp_path)
    (tmp_path / "sub/a.txt").write_text("moved\n", encoding="utf-8")
    commit(tmp_path / "sub", "move")
    assert regression.snapshot(tmp_path) != before
