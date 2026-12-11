"""heard.py（依頼の許可の原文を人の発言と照合し、最初の承認の人の返事の代わりに数える）。transcript は一時の設定の置き場（CLAUDE_CONFIG_DIR）に置く。"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_advisor_approval import PLUGIN, both_ran, by_advisor, out
from test_autopilot import GOOD_SPEC, init_spec, repo, state, user_says  # noqa: F401

sys.path.insert(0, str(PLUGIN / "scripts"))
import light_rules  # noqa: E402

HEARD = PLUGIN / "scripts" / "heard.py"
PARENT = "parent-1"
HUMAN = {"kind": "human"}

# 許可の種類 → (spec.md を人の返事が要る形にする置き換え, 依頼の許可の行の種類)
KINDS = {
    "qa_target": ("- QA の書き込み先:", "- QA の書き込み先: 検証用のバケット", "QA の書き込み先"),
    "deploy_command": ("- デプロイの起動:", "- デプロイの起動: コマンド: ./deploy.sh", "デプロイの起動"),
    "rollback_command": ("- ロールバック:", "- ロールバック: コマンド: ./rollback.sh", "ロールバック"),
    "iac": ("- playbook: feature", "- playbook: feature、iac", "iac"),
}
ASK = "検証用のバケットに書いてよい"


def write_spec(repo, kind, rows, extra="", slug="game"):
    d = init_spec(repo, slug)
    old, new, _ = KINDS[kind]
    text = GOOD_SPEC.replace(old, new) + extra + "\n## 依頼の許可\n" + rows
    (d / "spec.md").write_text(text, encoding="utf-8")
    return d


def row(kind, quote=ASK, session=None):
    return f"- {KINDS[kind][2]}: 「{quote}」" + (f"（session: {session}）" if session else "") + "\n"


def transcript_file(session):
    f = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / f"{session}.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    return f


def says(session, *rows):
    """rows は (本文, origin の dict か None)。origin が None の行は origin を書かない。"""
    lines = [{"type": "user", **({"origin": o} if o else {}), "message": {"role": "user", "content": t}} for t, o in rows]
    transcript_file(session).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lines), encoding="utf-8")


def approve(repo, d):
    time.sleep(0.02)
    both_ran(asked=d)
    return by_advisor(repo, d)


@pytest.mark.parametrize("kind", KINDS)
def test_approve_by_advisor_counts_a_grant_quoted_from_this_sessions_human_prompt(repo, kind):
    """R1・R3: このセッションの人の発言に原文があれば、人の返事を求めずに承認し、数えた種類と transcript のファイル名を NOTE に出す。"""
    d = write_spec(repo, kind, row(kind))
    user_says(repo, prompt=f"夜に回す。{ASK}。以上")
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"
    assert f"NOTE: " in out(r) and KINDS[kind][2] in out(r) and "s1.jsonl" in out(r), out(r)


@pytest.mark.parametrize("kind", KINDS)
def test_approve_by_advisor_counts_a_grant_quoted_from_the_named_parent_session(repo, kind):
    """R1・R3: 行が名指しした親セッションの人の発言に原文があれば通り、NOTE に親の transcript のファイル名が出る。"""
    d = write_spec(repo, kind, row(kind, session=PARENT))
    says(PARENT, ("親の最初の発言", HUMAN), (f"{ASK}。頼む", HUMAN))
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert f"{PARENT}.jsonl" in out(r), out(r)


def not_found_cases():
    """(名前, 名指し, 置く transcript の関数)。どれも原文が人の発言として見つからない形。"""
    return {
        "agent_wrote_it_in_a_row_without_origin": (None, lambda: user_this("別の話", extra=[(ASK, None)])),
        "this_transcript_has_no_origin_at_all": (None, lambda: user_this("別の話", origin=None)),
        "parent_quote_but_the_row_names_nobody": (None, lambda: says(PARENT, (ASK, HUMAN))),
        "another_session_that_the_row_does_not_name": (PARENT, lambda: says("other-2", (ASK, HUMAN))),
        "named_session_has_no_transcript": (PARENT, lambda: None),
        "named_session_row_is_not_human": (PARENT, lambda: says(PARENT, (ASK, {"kind": "peer"}), (ASK, None))),
        "quote_only_inside_a_system_reminder": (PARENT, lambda: says(PARENT, (f"<system-reminder>\n{ASK}\n</system-reminder>\nOK", HUMAN))),
        "quote_only_inside_a_bash_stdout": (PARENT, lambda: says(PARENT, (f"<bash-input>cat spec.md</bash-input><bash-stdout>- QA の書き込み先: 「{ASK}」</bash-stdout><bash-stderr></bash-stderr>", HUMAN))),
        "quote_only_inside_a_bash_stderr": (PARENT, lambda: says(PARENT, (f"<bash-input>cat spec.md</bash-input><bash-stdout></bash-stdout><bash-stderr>{ASK}</bash-stderr>", HUMAN))),
        "quote_after_a_closing_tag_string_inside_a_bash_stdout": (PARENT, lambda: says(PARENT, (f"<bash-input>cat spec.md</bash-input><bash-stdout>閉じタグ </bash-stdout> の説明\n- QA の書き込み先: 「{ASK}」</bash-stdout><bash-stderr></bash-stderr>", HUMAN))),
        "quote_after_a_closing_tag_string_inside_a_system_reminder": (PARENT, lambda: says(PARENT, (f"OK<system-reminder>\n閉じタグ </system-reminder> の説明\n{ASK}\n</system-reminder>", HUMAN))),
        "quote_only_in_a_system_reminder_block_of_a_list": (PARENT, lambda: says(PARENT, ([{"type": "text", "text": "OK"}, {"type": "text", "text": f"<system-reminder>\n{ASK}\n</system-reminder>"}], HUMAN))),
        "quote_after_a_system_reminder_tag_in_the_middle_of_a_list_text_block": (PARENT, lambda: says(PARENT, ([{"type": "text", "text": f"OK<system-reminder>\n閉じタグ </system-reminder> の説明\n{ASK}\n</system-reminder>"}], HUMAN))),
    }


def test_approve_by_advisor_counts_a_human_text_block_next_to_a_system_reminder_block(repo):
    """R2: 本文が list なら、system-reminder で始まる塊を除いた text の塊は人の発言として読む。"""
    d = write_spec(repo, "qa_target", row("qa_target", session=PARENT))
    says(PARENT, ([{"type": "text", "text": "<system-reminder>\n文脈\n</system-reminder>"}, {"type": "text", "text": f"{ASK}。頼む"}], HUMAN))
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert f"{PARENT}.jsonl" in out(r), out(r)


def user_this(text, origin=HUMAN, extra=()):
    """このセッション（s1）の transcript に、人の発言の記録つきで行を書く。"""
    from test_autopilot import host_writes, prompt_hook
    host_writes({"type": "user", **({"origin": origin} if origin else {}), "message": {"role": "user", "content": text}})
    for t, o in extra:
        host_writes({"type": "user", **({"origin": o} if o else {}), "message": {"role": "user", "content": t}})
    prompt_hook(Path.cwd(), "s1", text)


@pytest.mark.parametrize("case", not_found_cases())
def test_approve_by_advisor_still_asks_the_human_when_the_quote_is_not_in_a_human_prompt(repo, case, monkeypatch):
    """R2: 原文が人の発言に見つからないとき、今と同じ ERROR で人の返事を求め、見つからなかった行と `（session: <id>）` の足し方を書く。"""
    named, place = not_found_cases()[case]
    monkeypatch.chdir(repo)
    d = write_spec(repo, "qa_target", row("qa_target", session=named))
    place()
    r = approve(repo, d)
    assert r.returncode == 1 and state(d)["phase"] == "discovery", out(r)
    assert "人の返事" in out(r) and "QA の書き込み先" in out(r) and ASK in out(r) and "（session: " in out(r), out(r)


def test_grant_never_clears_the_deploy_section_shape_error_or_an_unconfirmed_premise(repo):
    """変えない挙動: 節の形の ERROR と未確認の前提は、依頼の許可があっても外さない。"""
    d = write_spec(repo, "qa_target", row("qa_target") + row("qa_target", session=PARENT),
                   extra="")
    text = (d / "spec.md").read_text(encoding="utf-8")
    text = text.replace("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", "- 前提: 保存先の形式は旧版と同じ\n  - 未確認: legacy.json の形式を読めていない")
    (d / "spec.md").write_text(text, encoding="utf-8")
    says(PARENT, (ASK, HUMAN))
    user_says(repo, prompt=ASK)
    r = approve(repo, d)
    assert r.returncode == 1 and "未確認の前提" in out(r) and state(d)["phase"] == "discovery", out(r)


def test_first_errors_takes_a_function_and_drops_only_the_kinds_it_passes():
    """R1: 照合の関数（種類・原文・session を受けてファイル名か None を返す）が通した種類の ERROR だけを外す。"""
    text = GOOD_SPEC.replace("- QA の書き込み先:", "- QA の書き込み先: 検証用のバケット").replace("- ロールバック:", "- ロールバック: コマンド: ./rollback.sh") \
        + "\n## 依頼の許可\n" + row("qa_target") + row("rollback_command", "戻してよい")
    assert len(light_rules.first_errors(text)) == 4  # 残った 2 つの ERROR と、見つからなかった 2 行
    errs = light_rules.first_errors(text, lambda kind, quote, session: "t.jsonl" if kind == "QA の書き込み先" else None)
    assert len(errs) == 2 and "ロールバック" in errs[0] and "戻してよい" in errs[1], errs
    assert light_rules.first_errors(text, lambda kind, quote, session: "t.jsonl") == []


def test_heard_cli_writes_the_named_parents_human_prompts_outside_the_repo(repo):
    """R4: `heard.py <dir>` は、名指しした親セッションの origin が human の行の本文だけを repo の外に書いてパスを出す。"""
    d = write_spec(repo, "qa_target", row("qa_target", session=PARENT))
    says(PARENT, ("親の人の発言 1", HUMAN), ("subagent の報告", {"kind": "peer"}), ("origin の無い行", None), ("親の人の発言 2\n2 行目", HUMAN))
    r = subprocess.run([sys.executable, str(HEARD), str(d)], capture_output=True, text=True, cwd=repo)
    assert r.returncode == 0, r.stderr
    path = Path(r.stdout.strip().split()[-1])
    assert path.parent == Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "heard" and repo not in path.parents
    body = path.read_text(encoding="utf-8")
    assert body.index("親の人の発言 1") < body.index("親の人の発言 2\n2 行目")
    assert "subagent の報告" not in body and "origin の無い行" not in body


def test_heard_cli_says_why_when_no_session_is_named_or_the_transcript_is_missing(repo):
    d = write_spec(repo, "qa_target", row("qa_target"))
    r = subprocess.run([sys.executable, str(HEARD), str(d)], capture_output=True, text=True, cwd=repo)
    assert r.returncode == 0 and "名指し" in r.stdout and not (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "heard").exists(), r.stdout
    d = write_spec(repo, "qa_target", row("qa_target", session="nobody-9"), slug="other")
    r = subprocess.run([sys.executable, str(HEARD), str(d)], capture_output=True, text=True, cwd=repo)
    assert r.returncode == 0 and "nobody-9" in r.stdout and "読めない" in r.stdout, r.stdout


@pytest.mark.parametrize("make", ["missing", "directory", "not_utf8"])
def test_heard_cli_says_why_and_exits_0_when_spec_md_cannot_be_read(repo, make):
    """R4: spec.md を読めない dir では、said.py と同じ形で理由を 1 行出して rc=0 で終わる（traceback を出さない）。"""
    d = repo / "nospec"
    d.mkdir()
    if make == "directory":
        (d / "spec.md").mkdir()
    elif make == "not_utf8":
        (d / "spec.md").write_bytes(b"\xff\xfe\x00bad")
    r = subprocess.run([sys.executable, str(HEARD), str(d)], capture_output=True, text=True, cwd=repo)
    assert r.returncode == 0 and r.stdout.startswith("heard: ") and "spec.md を読めない" in r.stdout and "Traceback" not in r.stderr, out(r)


def append_broken_row(session):
    with transcript_file(session).open("a", encoding="utf-8") as f:
        f.write('{"origin": {"kind": "human"}, "message": \n')


def test_heard_cli_reports_the_broken_rows_it_skipped(repo):
    """R4: 名指しした親の transcript に origin を含む壊れた行があれば、書いたパスと壊れた行の数を出力の行に出す。"""
    d = write_spec(repo, "qa_target", row("qa_target", session=PARENT))
    says(PARENT, ("親の人の発言", HUMAN))
    append_broken_row(PARENT)
    r = subprocess.run([sys.executable, str(HEARD), str(d)], capture_output=True, text=True, cwd=repo)
    assert r.returncode == 0 and "heard: " in r.stdout and "壊れた行 1 本を読み飛ばした" in r.stdout, r.stdout


def test_heard_cli_reports_the_error_type_when_the_transcript_cannot_be_read(repo, monkeypatch):
    """R4: 読めない transcript は、読めなかった型を出力の行に出す。"""
    import heard
    d = write_spec(repo, "qa_target", row("qa_target", session=PARENT))
    says(PARENT, ("親の人の発言", HUMAN))
    monkeypatch.setattr(heard, "human_texts", lambda path, **_: (_ for _ in ()).throw(PermissionError("denied")))
    lines = []
    monkeypatch.setattr("builtins.print", lambda *a, **k: lines.append(" ".join(map(str, a))))
    assert heard.main([str(d)]) == 0
    assert any(PARENT in l and "読めない" in l and "PermissionError" in l for l in lines), lines


def test_approve_by_advisor_notes_the_broken_rows_when_the_quote_is_not_found(repo, monkeypatch):
    """R2: 原文が見つからないとき、読み飛ばした壊れた行の数が NOTE に出る（「見つからない」と同じ形にしない）。"""
    monkeypatch.chdir(repo)
    d = write_spec(repo, "qa_target", row("qa_target", session=PARENT))
    says(PARENT, ("別の話", HUMAN))
    append_broken_row(PARENT)
    r = approve(repo, d)
    assert r.returncode == 1 and "人の発言に見つからない" in out(r) and "壊れた行 1 本を読み飛ばした" in out(r), out(r)


def test_matcher_notes_the_error_type_of_an_unreadable_transcript(tmp_path, monkeypatch):
    """R2: 読めない transcript は、型を NOTE に足して見つからないものとして扱う。"""
    import heard
    monkeypatch.setattr(heard, "human_texts", lambda path, **_: (_ for _ in ()).throw(PermissionError("denied")))
    notes = []
    assert heard.matcher(str(tmp_path / "own.jsonl"), notes)("QA の書き込み先", ASK, None) is None
    assert len(notes) == 1 and "own.jsonl" in notes[0] and "PermissionError" in notes[0], notes


def test_first_errors_does_not_call_heard_for_a_kind_that_has_no_error():
    """R3: QA の書き込み先が空なら、依頼の許可に QA の行があっても照合せず、「人の返事の代わりに数えた」の NOTE の元を作らない。"""
    calls = []
    text = GOOD_SPEC + "\n## 依頼の許可\n" + row("qa_target")
    assert light_rules.first_errors(text, lambda *a: calls.append(a)) == []
    assert calls == []


def fragment_cases():
    """(人の発言, 原文)。どれも人の発言の 1 文以上のまとまりではない原文（inputs/R2.md の最後の 3 行と、同じ判定を通る形）。"""
    said = "夜に回して。 以上。"
    return {
        "one_character_fragment": (said, "て"),
        "only_whitespace": (said, " "),
        "only_punctuation": (said, "。"),
        "punctuation_standing_alone_between_sentence_breaks": ("夜に回して。！ 以上。", "！"),
        "symbols_standing_alone_between_sentence_breaks": ("夜に回して。→。", "→"),
        "starts_in_the_middle_of_a_sentence": (f"夜に回す。{ASK}。", "バケットに書いてよい"),
        "ends_in_the_middle_of_a_sentence": (f"夜に回す。{ASK}。", "検証用のバケット"),
        "starts_after_a_comma": (f"夜に回して、{ASK}。", ASK),
    }


@pytest.mark.parametrize("case", fragment_cases())
def test_approve_by_advisor_asks_the_human_when_the_quote_is_not_a_whole_sentence_of_a_human_prompt(repo, case):
    """R2: 原文の始まりと終わりが人の発言の文の切れ目に当たらないか、空白・句読点・記号だけなら、見つからないものとして人の返事を求める。"""
    said, quote = fragment_cases()[case]
    d = write_spec(repo, "qa_target", row("qa_target", quote))
    user_says(repo, prompt=said)
    r = approve(repo, d)
    assert r.returncode == 1 and state(d)["phase"] == "discovery", out(r)
    assert "人の返事" in out(r) and f"「{quote}」は、人の発言に見つからない" in out(r), out(r)


@pytest.mark.parametrize("case", fragment_cases())
def test_quote_is_not_in_sentences_when_it_is_a_fragment(case):
    import heard
    said, quote = fragment_cases()[case]
    assert not heard.in_sentences(quote, said)


@pytest.mark.parametrize("said,quote", [
    (f"夜に回す。{ASK}。以上", ASK),
    (f"夜に回す。{ASK}。以上", f"{ASK}。"),
    (f"夜に回す。{ASK}。以上", f"夜に回す。{ASK}"),
    ("マージしてよい", "マージしてよい"),
    ("夜に回して。 以上。", "以上"),
    (f"夜に回す\n  {ASK}\n以上", ASK),
    (f"夜に回す\r\n{ASK}\r\n", ASK),
    (f"頼む！{ASK}?", ASK),
    (f"{ASK}。", f" {ASK} "),
    (f"{ASK}かは後で決める。{ASK}。", ASK),
], ids=["before_a_full_stop", "with_its_full_stop", "two_sentences", "whole_body", "short_sentence_after_a_space",
        "indented_line", "crlf_line", "after_an_exclamation_and_before_a_question", "spaces_inside_the_brackets", "second_occurrence_is_whole"])
def test_quote_is_in_sentences_when_both_ends_fall_on_sentence_breaks(said, quote):
    """R1: 始まりと終わりが文の切れ目（本文の頭と終わり・改行・。！？!? の直後。原文の終わりは句点の直前でもよい）なら、短くても通す。"""
    import heard
    assert heard.in_sentences(quote, said)


@pytest.mark.parametrize("bad", [
    f"- QA の書き込み先: 「{ASK}」(session: {PARENT})",
    f"-QA の書き込み先: 「{ASK}」",
    f"- QA の書き込み先: {ASK}",
    f"  - QA の書き込み先: 「{ASK}」",
    f"- QA の書込先: 「{ASK}」",
], ids=["half_width_parentheses", "no_space_after_the_dash", "no_brackets", "indented", "unknown_kind"])
def test_first_errors_names_a_grant_row_out_of_form_while_a_human_reply_is_needed(bad):
    """R2（low）: `## 依頼の許可` の行のうち形に当たらない行を、人の返事を求める ERROR に名指しする。人の返事が要らない spec は止めない。"""
    needs = GOOD_SPEC.replace("- QA の書き込み先:", "- QA の書き込み先: 検証用のバケット")
    errs = light_rules.first_errors(needs + "\n## 依頼の許可\n" + bad + "\n", lambda *a: "t.jsonl")
    assert any(bad.strip() in e and "形に当たらない" in e for e in errs), errs
    assert light_rules.first_errors(GOOD_SPEC + "\n## 依頼の許可\n" + bad + "\n", lambda *a: "t.jsonl") == []


def test_approve_by_advisor_names_the_grant_row_written_with_half_width_parentheses(repo):
    """R2（low）: 半角の括弧で `(session: <id>)` と書いた行は数えず、ERROR にその行を出す。"""
    bad = f"- QA の書き込み先: 「{ASK}」(session: {PARENT})"
    d = write_spec(repo, "qa_target", bad + "\n")
    says(PARENT, (f"{ASK}。", HUMAN))
    r = approve(repo, d)
    assert r.returncode == 1 and state(d)["phase"] == "discovery", out(r)
    assert bad in out(r) and "形に当たらない" in out(r), out(r)
