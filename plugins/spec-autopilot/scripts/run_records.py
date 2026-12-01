"""init が commit から外すもの（置き場の .gitignore・実行の記録・評価役の検査スクリプト）と、done の後に commit するものの知らせ。stages だけに依る下の層。"""
import sys
from pathlib import Path

from stages import git_lines, try_git


def keep_out_of_commits(root, uncommitted):
    """追っていない置き場には中身が `*` の .gitignore を書き（そのファイル自身も無視され、効くのはこの worktree だけ）、
    追い始めた置き場からは、前の init が書いたその .gitignore を消す。"""
    for k in ("docs/specs/", "docs/adr/"):
        p = root / k / ".gitignore"
        if k in uncommitted:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("*\n", encoding="utf-8")
        elif p.is_file() and p.read_text(encoding="utf-8") == "*\n" and not git_lines(root, "ls-files", "--", str(p.relative_to(root))):
            p.unlink()


def keep_run_records_out(root, s):
    """docs/specs を追う repo だけ、置き場の .gitignore に実行の記録の 2 行を足し（重ねず、ほかの行は残す）、git がまだ追う分は外し方を NOTE に出す。"""
    if "docs/specs/" in (s.get("uncommitted") or []):
        return
    ignore = ("*/state.json", "*/awaits.jsonl")
    spec = [f":(glob)docs/specs/{ln}" for ln in ignore]  # pathspec の `*` は `/` をまたぐので glob にして .gitignore の行と同じ範囲にする
    p = root / "docs" / "specs" / ".gitignore"
    lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    p.write_text("".join(f"{ln}\n" for ln in [*lines, *(x for x in ignore if x not in lines)]), encoding="utf-8")
    out = try_git(root, ["ls-files", "-z", "--", *spec])
    if n := len([f for f in out.stdout.split("\0") if f]) if out and out.returncode == 0 else 0:
        print(f"NOTE: 実行の記録（state.json・awaits.jsonl）を git がまだ {n} 件追っている。ファイルは消さずに外すには `git ls-files -z -- {' '.join(map(repr, spec))} | xargs -0 git rm --cached -q --` を回す（init は index を変えない）", file=sys.stderr)


def commit_note(s):
    """done の後に commit するものの知らせ。spec を commit しない repo では commit させない。"""
    if "docs/specs/" in (s.get("uncommitted") or []):
        return "spec・state.json・qa.md・tasks.md は commit しない（この repo は docs/specs を commit していない）"
    return "state.json・awaits.jsonl は commit しない（docs/specs/.gitignore で外してある）。qa.md・tasks.md を commit する"


def exclude_check_scripts(root):
    """評価役が直しの確かめのために残す .autopilot-qa/ を、git add -A が拾わないようにする（git の外では何もしない）。"""
    out = try_git(root, ["rev-parse", "--git-path", "info/exclude"])
    if not out or out.returncode != 0:
        return
    p = Path(out.stdout.strip())
    p = p if p.is_absolute() else root / p
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    if ".autopilot-qa/" not in lines:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join([*lines, ".autopilot-qa/"]) + "\n", encoding="utf-8")
