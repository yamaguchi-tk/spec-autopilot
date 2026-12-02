"""spec に決めていない点（「人が決める」「未決」「TBD」）が残ったまま承認に進めないことを、入口（CLI lint）から確かめる。"""
import pytest

from test_autopilot import GOOD_SPEC, repo  # noqa: F401（repo は fixture）
from test_stages import lint

LINE = "- playbook: feature\n"


def with_line(line):
    return GOOD_SPEC.replace(LINE, f"{LINE}{line}\n")


def test_good_spec_passes(repo):
    assert lint(repo, GOOD_SPEC).returncode == 0


@pytest.mark.parametrize("word", ["未決", "TBD", "tbd"])
def test_lint_rejects_undecided_words(repo, word):
    r = lint(repo, with_line(f"- 通知の先は{word}"))
    assert r.returncode == 1 and word in r.stdout, r.stdout


def test_undecided_word_in_a_comment_does_not_count(repo):
    r = lint(repo, with_line("<!-- 未決の点はここに書かない -->"))
    assert r.returncode == 0, r.stdout


def test_a_settled_sentence_with_hito_ga_kimeru_passes(repo):
    # 「マージは人が決める」は、人に残すと決めた文で、決めていない点ではない
    assert lint(repo, with_line("- マージは人が決める")).returncode == 0


def test_undecided_word_in_a_multiline_comment_does_not_count(repo):
    assert lint(repo, with_line("<!--\n未決\n-->")).returncode == 0


def test_undecided_word_after_an_unclosed_comment_counts(repo):
    assert lint(repo, with_line("<!-- 未決")).returncode == 1
