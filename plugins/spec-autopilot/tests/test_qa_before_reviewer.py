"""docs/specs/2026-12-18-deploy-qa-loop の 2 本目の R2 の評価役の指摘。デプロイの成功の後、QA 役が qa.md を書く前に `qa` を打ったら、QA 役の起動を案内する。
「次の PR に進む」とだけ案内すると、QA をせずに次の PR へ進む。QA のコマンドは、投稿などの書き込みを 2 度しないよう、qa.md が書かれてから回す。"""
import os

import pytest

from test_min_fixtures import out, repo, run, state
from test_min_qa import MERGE_OID, merged, qa_repo, ran, set_runs


def without_fresh_qa(d, kind):
    if kind == "none":
        (d / "qa.md").unlink()
    else:  # 前の PR の QA の記録（マージより古い）
        os.utime(d / "qa.md", (1, 1))


@pytest.mark.parametrize("kind", ["none", "old"])
def test_qa_after_the_deploy_asks_for_the_reviewer_before_the_next_pr(qa_repo, tmp_path, kind):
    d, mark = merged(qa_repo, tmp_path)
    without_fresh_qa(d, kind)
    set_runs(("deploy", "completed", "success", MERGE_OID))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "QA 役" in out(r) and "qa.md" in out(r), out(r)
    assert out(r).index("QA 役") < out(r).index("次の PR") and ran(mark) == 0 and state(d)["phase"] == "merged", out(r)


def test_qa_with_a_behavior_not_satisfied_still_points_to_the_next_pr(qa_repo, tmp_path):
    d, mark = merged(qa_repo, tmp_path)
    stat = (d / "qa.md").stat()
    (d / "qa.md").write_text("- B1: 満たさない — 入力・結果\n", encoding="utf-8")
    os.utime(d / "qa.md", (stat.st_atime, stat.st_mtime))
    set_runs(("deploy", "completed", "success", MERGE_OID))
    r = run(qa_repo, "qa", str(d))
    assert r.returncode == 1 and "B1" in out(r) and "次の PR" in out(r) and ran(mark) == 1, out(r)
