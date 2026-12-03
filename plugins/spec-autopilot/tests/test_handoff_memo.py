"""目的の spec の子の区切りのメモ（親の spec のディレクトリの handoff.md）を、status が知らせることを確かめる。"""
import sys

import pytest

from test_autopilot import PLUGIN, repo  # noqa: F401（repo は fixture）

sys.path.insert(0, str(PLUGIN / "scripts"))
import goal  # noqa: E402


@pytest.fixture(autouse=True)
def no_outer_repo(tmp_path, monkeypatch):
    """handoff_lines は git の repo なら exclude に書く。tmp_path の上の作業ツリーに書かないよう、git の探索を tmp_path で止める。"""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))


def child(tmp_path, parent_line="- 親 spec: 2026-01-01-parent"):
    (tmp_path / "2026-01-01-parent").mkdir()
    d = tmp_path / "2026-01-02-child"
    d.mkdir()
    (d / "spec.md").write_text(f"# c\n\n## 制約\n\n{parent_line}\n", encoding="utf-8")
    return d


def test_status_line_points_to_the_memo_when_it_exists(tmp_path):
    d = child(tmp_path)
    memo = tmp_path / "2026-01-01-parent" / "handoff.md"
    memo.write_text("- 次: status の残りから\n", encoding="utf-8")
    assert goal.handoff_lines(d) == [f"引き継ぎのメモ: {memo}（読んでから続ける）"]


def test_no_line_without_the_memo(tmp_path):
    assert goal.handoff_lines(child(tmp_path)) == []


def test_no_line_without_a_parent(tmp_path):
    assert goal.handoff_lines(child(tmp_path, "- playbook: feature")) == []


def test_no_line_when_spec_is_missing(tmp_path):
    assert goal.handoff_lines(tmp_path) == []


def test_parent_itself_shows_its_memo(tmp_path):
    p = tmp_path / "2026-01-01-parent"
    p.mkdir()
    (p / "spec.md").write_text("# p\n", encoding="utf-8")
    (p / "handoff.md").write_text("x\n", encoding="utf-8")
    assert goal.handoff_lines(p) == [f"引き継ぎのメモ: {p / 'handoff.md'}（読んでから続ける）"]


def test_undecodable_spec_gives_no_line(tmp_path):
    d = child(tmp_path)
    (d / "spec.md").write_bytes(b"\xff\xfe\x00bad")
    assert goal.handoff_lines(d) == []


def test_cli_status_shows_the_memo_line(repo):
    from test_autopilot import run
    r = run(repo, "init", "parent")
    parent = __import__("pathlib").Path(r.stdout.strip())
    (parent / "handoff.md").write_text("x\n", encoding="utf-8")
    s = run(repo, "status", str(parent))
    assert "引き継ぎのメモ:" in s.stdout, s.stdout


def test_empty_parent_name_is_rejected_by_child_errors(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / ".claude-config"))
    d = child(tmp_path, "- 親 spec:\n- 親の要件: R1")
    errors, _ = goal.child_errors(d, "x", "s", 0.0)
    assert any("親 spec" in e and "1 行要る" in e for e in errors), errors


def test_empty_parent_name_gives_no_memo_line(tmp_path):
    (tmp_path / "handoff.md").write_text("x\n", encoding="utf-8")
    assert goal.handoff_lines(child(tmp_path, "- 親 spec:")) == []


def test_status_keeps_the_memo_out_of_git(repo):
    import subprocess
    from test_autopilot import run
    parent = __import__("pathlib").Path(run(repo, "init", "parent").stdout.strip())
    (repo / "docs" / "specs" / ".gitignore").unlink()  # 前の版の init で作った repo（行が無い）
    exclude = repo / ".git" / "info" / "exclude"
    exclude.write_text("".join(f"{x}\n" for x in exclude.read_text().splitlines() if "handoff.md" not in x) + "docs/specs/*/handoff.md\n")  # 0.1.32 が書いた広い行
    (parent / "handoff.md").write_text("x\n", encoding="utf-8")
    rel = parent.relative_to(repo) / "handoff.md"
    assert run(repo, "status", str(parent)).returncode == 0
    assert subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=repo).returncode == 0
    added = [x for x in exclude.read_text().splitlines() if "handoff.md" in x]
    assert added == [f"/{rel.as_posix()}"]  # そのメモ 1 本だけ。clone のほかの spec のメモには効かせない
    other = rel.parent.parent / "2026-01-01-other" / "handoff.md"
    assert subprocess.run(["git", "check-ignore", "-q", str(other)], cwd=repo).returncode == 1


def test_lineup_next_keeps_the_memo_out_of_git_and_points_to_it(repo):
    """status を通らずに lineup.py next で着手した spec でも、メモを git に載せず、着手の出力でメモを知らせる。"""
    import subprocess
    from test_lineup import line, queue, spec
    a = spec(repo, "a")
    queue(repo, a)
    (repo / "docs" / "specs" / ".gitignore").unlink(missing_ok=True)  # 前の版の init で作った repo（行が無い）
    exclude = repo / ".git" / "info" / "exclude"
    exclude.write_text("".join(f"{x}\n" for x in exclude.read_text().splitlines() if "handoff.md" not in x))
    (a / "handoff.md").write_text("x\n", encoding="utf-8")
    rel = (a / "handoff.md").relative_to(repo)
    assert subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=repo).returncode == 1
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"引き継ぎのメモ: {a / 'handoff.md'}" in r.stdout
    assert subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=repo).returncode == 0
    assert [x for x in exclude.read_text().splitlines() if "handoff.md" in x] == [f"/{rel.as_posix()}"]


def test_lineup_next_on_a_child_keeps_the_parents_memo_out_of_git(repo):
    """子に lineup.py next で着手すると、親のディレクトリのメモを exclude に足し、着手の出力で知らせる。"""
    import subprocess
    from test_goal_child import both_ran, child_spec, parent_goal, queue_by_advisor
    from test_lineup import line
    parent = parent_goal(repo)
    d = child_spec(repo, parent)
    both_ran(asked=d)
    assert queue_by_advisor(repo, d).returncode == 0
    (repo / "docs" / "specs" / ".gitignore").unlink(missing_ok=True)
    exclude = repo / ".git" / "info" / "exclude"
    exclude.write_text("".join(f"{x}\n" for x in exclude.read_text().splitlines() if "handoff.md" not in x))
    (parent / "handoff.md").write_text("x\n", encoding="utf-8")
    rel = (parent / "handoff.md").relative_to(repo)
    assert subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=repo).returncode == 1
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"引き継ぎのメモ: {parent / 'handoff.md'}" in r.stdout
    assert subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=repo).returncode == 0
