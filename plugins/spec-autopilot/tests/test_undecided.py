"""spec に決めていない点（「未決」「TBD」）が残ったまま承認に進めないことを、入口（CLI lint）から確かめる。"""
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
    r = lint(repo, with_line("<!-- 未決"))
    assert r.returncode == 1 and "決めていない点「未決」" in r.stdout, r.stdout


@pytest.mark.parametrize("word", ["未決済の注文", "未決裁の申請", "未決算", "TBDX", "XTBD"])
def test_compound_words_are_not_undecided(repo, word):
    assert lint(repo, with_line(f"- 対象は{word}")).returncode == 0


def test_error_shows_the_line(repo):
    r = lint(repo, with_line("- 通知の先は未決"))
    assert "- 通知の先は未決" in r.stdout, r.stdout


@pytest.mark.parametrize("line", ["- 置き場は `src/tbd.js`", "    - URL: https://example.com/tbd/page", "- 旗は TBD_FLAG", "- 版は TBD2"])
def test_code_url_and_identifiers_are_not_undecided(repo, line):
    assert lint(repo, with_line(line)).returncode == 0


@pytest.mark.parametrize("line", ["- 置き場は `feature-tbd`", "  - path: `src/tbd/x.py`", "  - 人の発言: 「通知の先は未決です」", "- 名は `a.tbd`"])
def test_identifiers_and_quoted_words_are_not_undecided(repo, line):
    assert lint(repo, with_line(line)).returncode == 0, lint(repo, with_line(line)).stdout


def test_word_after_a_url_on_the_same_line_counts(repo):
    r = lint(repo, with_line("    - URL: https://example.com/page、通知の先はTBD"))
    assert r.returncode == 1 and "TBD" in r.stdout, r.stdout


def test_word_in_a_code_block_counts(repo):
    # コードブロックの見分けは描画とずれうるので、外さずに数える（止める側に倒す）
    assert lint(repo, with_line("```\nTBD\n```")).returncode == 1


@pytest.mark.parametrize("line", [
    "```\n- 通知の先は TBD",
    "```\n例:\n    ```\n```\n- 通知の先は TBD\n```text\nx\n```",
    "- 通知の先は TBD.",
    "- 通知の先は TBD/未定",
    "  - 人の発言: 「Slack に送る」。チャンネルは TBD",
    "- 人の発言: 通知の先は TBD",
    "- 期日: 2026-12-TBD",
    "- 通知の先: Slack/TBD",
    "- 版: v2.TBD",
    "- TBD-1",
])
def test_these_still_count(repo, line):
    r = lint(repo, with_line(line))
    assert r.returncode == 1 and "決めていない点" in r.stdout, r.stdout


def test_a_human_line_that_premises_accepts_is_not_undecided_even_with_two_quotes(repo):
    # premises.py が 1 行の「人の発言」と読む行は、原文の引用として丸ごと数えない（2 つ目の「」の中も）
    assert lint(repo, with_line("  - 人の発言: 「通知は」「未決です」")).returncode == 0


@pytest.mark.parametrize("line", ["- 人の発言: 「通知の先は未決です」", "  - 人の発言: 「原文」 通知の先は未決",
                                  "  - 人の発言: 「OK」 ただし通知の先は未決 「以上」"])
def test_a_line_that_premises_does_not_read_as_a_human_quote_counts(repo, line):
    # 字下げの無い行・」の後ろに本文が続く行・「」の組の間の本文は、原文の引用ではないので数える
    r = lint(repo, with_line(line))
    assert "決めていない点「未決」" in r.stdout, r.stdout
