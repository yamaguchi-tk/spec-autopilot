"""承認の門の起点を、承認の中身のハッシュを lint が初めて見た時刻にする（R1・R2）。入口（lint・approve の CLI）から確かめる。"""
import hashlib
import json
import subprocess
import sys
import time

from test_advisor_approval import both_ran, out
from test_autopilot import CLI, GOOD_SPEC, PLUGIN, approved, init_spec, repo, run, state, user_says  # noqa: F401（repo は fixture）
from test_goal_child import child_spec, parent_goal, queue_by_advisor

sys.path.insert(0, str(PLUGIN / "scripts"))
import consent  # noqa: E402

OLD, NEW = "docs/adr/0007-game.md", "docs/adr/0008-game.md"
NUMBERED = GOOD_SPEC.replace("docs/adr/2026-01-01-game.md", OLD)


def numbered_spec(repo, d):
    """連番の ADR（0007）を指す spec にする。"""
    (repo / OLD).write_text("# ADR: canvas で描く\n\n- 直し方: 要らなくする\n", encoding="utf-8")
    (d / "spec.md").write_text(NUMBERED, encoding="utf-8")


def renumber(repo, d, text=NUMBERED):
    """改番: ADR のファイルを 0008 に改め、spec の先頭の行の連番だけを直す（text で本文を変えられる）。"""
    (repo / OLD).rename(repo / NEW)
    (d / "spec.md").write_text(text.replace(OLD, NEW), encoding="utf-8")


def lint_ok(repo, d):
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    time.sleep(0.02)


def approve(repo, d):
    return run(repo, "approve", str(d), "--by", "OK")


def test_content_sha_ignores_only_the_adr_number_digits_in_the_head():
    base = consent.content_sha(NUMBERED)
    assert consent.content_sha(NUMBERED.replace(OLD, NEW)) == base
    assert consent.content_sha(NUMBERED.replace("game.md", "other.md")) != base  # slug は残す
    assert consent.content_sha(NUMBERED.replace("列を消す", "列を消去する")) != base
    assert consent.content_sha(NUMBERED.replace("canvas で描く", "DOM で描く")) != base  # 作り方の節も含める


def test_lint_records_the_hash_once_and_only_when_it_passes(repo):
    d = init_spec(repo)
    numbered_spec(repo, d)
    (d / "spec.md").write_text(NUMBERED.replace("## 要件", "## 要件の間違い"), encoding="utf-8")
    assert run(repo, "lint", str(d)).returncode == 1
    assert "consent" not in state(d)
    (d / "spec.md").write_text(NUMBERED, encoding="utf-8")
    lint_ok(repo, d)
    first = state(d)["consent"]
    assert first["sha256"] == consent.content_sha(NUMBERED)
    assert set(first) == {"sha256", "at"}  # mtime・本文全体のハッシュは持たない
    lint_ok(repo, d)
    assert state(d)["consent"] == first  # 同じハッシュでは時刻を書き換えない
    (d / "spec.md").write_text(NUMBERED + "\n補足\n", encoding="utf-8")
    lint_ok(repo, d)
    assert state(d)["consent"]["sha256"] != first["sha256"] and state(d)["consent"]["at"] > first["at"]


def test_approve_does_not_record_the_hash_by_its_inner_lint(repo):
    d = init_spec(repo)
    user_says(repo)
    assert approve(repo, d).returncode == 0
    assert "consent" not in state(d)


def test_approve_passes_after_only_the_adr_number_is_fixed_when_linted_before_the_human_replied(repo):
    d = init_spec(repo)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    user_says(repo)
    time.sleep(0.02)
    renumber(repo, d)
    r = approve(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building"


def test_approve_asks_for_a_new_reply_when_text_other_than_the_adr_number_changes(repo):
    for slug, old, new in (("req", "横 1 列がそろったとき", "横 2 列がそろったとき"),  # 要件の文
                           ("how", "規則を純粋な JS に分け", "規則を純粋な TS に分け")):  # 作り方の節
        d = init_spec(repo, slug)
        numbered_spec(repo, d)
        lint_ok(repo, d)
        user_says(repo)
        time.sleep(0.02)
        renumber(repo, d, NUMBERED.replace(old, new))
        r = approve(repo, d)
        assert r.returncode != 0 and "人の発言が記録されていない" in r.stdout + r.stderr, old
        assert state(d)["phase"] == "discovery"
        (repo / NEW).rename(repo / OLD)


def test_approve_passes_when_the_linted_content_is_restored_after_an_unlinted_one_was_shown(repo):
    """lint(A) → lint せずに B に直す → 人の発言 → A に戻す。承認の起点を中身のハッシュだけで決めるので通る。
    lint を通さずに見せた B に OK をもらって A に戻す場合は、B の 3 の手順に反するので守らない（spec の非目標）。"""
    d = init_spec(repo)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    (d / "spec.md").write_text(NUMBERED.replace("横 1 列がそろったとき", "横 2 列がそろったとき"), encoding="utf-8")
    time.sleep(0.02)
    user_says(repo)
    time.sleep(0.02)
    (d / "spec.md").write_text(NUMBERED, encoding="utf-8")
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_approve_passes_when_only_the_mtime_changed_after_the_reply(repo):
    """git switch して戻す・merge --ff-only で、中身は lint の記録と同じまま spec.md の mtime だけ新しくなる（R1）。"""
    d = init_spec(repo)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    user_says(repo)
    time.sleep(0.02)
    (d / "spec.md").write_text(NUMBERED, encoding="utf-8")  # 本文は lint の時点と同じまま mtime だけ新しくなる
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_approve_passes_on_mtime_only_change_with_the_four_field_record_of_the_previous_version(repo):
    """前の版の lint が残した {sha256, full, at, mtime} の記録を持つ spec でも、同じく決まる（R3）。"""
    d = init_spec(repo)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    s = state(d)
    s["consent"] = {**s["consent"], "full": hashlib.sha256(NUMBERED.encode()).hexdigest(), "mtime": (d / "spec.md").stat().st_mtime}
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    user_says(repo)
    time.sleep(0.02)
    (d / "spec.md").write_text(NUMBERED, encoding="utf-8")
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


B_TEXT = NUMBERED.replace("横 1 列がそろったとき", "横 2 列がそろったとき")


def linted_a_then_b_shown(repo, slug):
    """R4 の手順: lint(A) → 照合役の ng か人の直しの指示で B に直す → 示し直す前に lint(B) → 人の発言。"""
    d = init_spec(repo, slug)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    (d / "spec.md").write_text(B_TEXT, encoding="utf-8")
    lint_ok(repo, d)
    user_says(repo)
    time.sleep(0.02)
    return d


def test_approve_passes_a_renumber_of_the_content_linted_again_before_it_was_shown(repo):
    d = linted_a_then_b_shown(repo, "relint")
    renumber(repo, d, B_TEXT)
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_approve_refuses_going_back_to_the_first_linted_content_after_the_relinted_one_was_shown(repo):
    for slug, renumbered in (("back", False), ("back-renumbered", True)):  # A そのまま・連番だけ違う A'
        d = linted_a_then_b_shown(repo, slug)
        if renumbered:
            renumber(repo, d)
        else:
            (d / "spec.md").write_text(NUMBERED, encoding="utf-8")
        r = approve(repo, d)
        assert r.returncode != 0 and "人の発言が記録されていない" in out(r), slug
        assert state(d)["phase"] == "discovery"
        if renumbered:
            (repo / NEW).rename(repo / OLD)


def test_approve_asks_for_a_reply_when_the_content_is_fixed_and_linted_again_after_the_reply(repo):
    d = init_spec(repo)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    user_says(repo)
    time.sleep(0.02)
    renumber(repo, d, NUMBERED.replace("横 1 列がそろったとき", "横 2 列がそろったとき"))
    lint_ok(repo, d)
    r = approve(repo, d)
    assert r.returncode != 0 and "人の発言が記録されていない" in out(r)
    assert state(d)["phase"] == "discovery"


def test_approve_asks_for_a_reply_when_the_spec_was_not_linted_before_it(repo):
    d = init_spec(repo)
    numbered_spec(repo, d)
    user_says(repo)
    time.sleep(0.02)
    renumber(repo, d)
    r = approve(repo, d)
    assert r.returncode != 0 and "人の発言が記録されていない" in r.stdout + r.stderr
    user_says(repo)
    assert approve(repo, d).returncode == 0


def test_a_block_after_the_record_still_needs_a_reply_after_the_block(repo):
    d = init_spec(repo)
    lint_ok(repo, d)
    user_says(repo)
    assert approve(repo, d).returncode == 0
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    r = approve(repo, d)
    assert r.returncode != 0 and "blockの後に人の発言が記録されていない" in r.stdout + r.stderr
    user_says(repo)
    assert approve(repo, d).returncode == 0


def test_a_broken_record_is_kept_aside_and_replaced_and_does_not_open_the_gate(repo):
    d = init_spec(repo)
    s = state(d)
    s["consent"] = {"sha256": consent.content_sha(GOOD_SPEC), "at": "あとで"}
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    user_says(repo)
    time.sleep(0.02)
    (d / "spec.md").write_text(GOOD_SPEC, encoding="utf-8")  # mtime を人の発言の後にする
    assert approve(repo, d).returncode != 0  # 壊れた記録は起点にせず、spec.md の最後の変更に戻る
    r = run(repo, "lint", str(d))
    assert r.returncode == 0 and "consent" in r.stdout
    kept = list(d.glob("state.json.consent-broken-*"))
    assert len(kept) == 1 and json.loads(kept[0].read_text(encoding="utf-8"))["at"] == "あとで"
    assert consent.valid(state(d)["consent"])
    lint_ok(repo, d)  # 2 回目は直った記録を残す。退避は増えない
    assert len(list(d.glob("state.json.consent-broken-*"))) == 1


def test_concurrent_lints_keep_the_other_keys_and_the_first_seen_time(repo):
    d = init_spec(repo)
    s = state(d)
    s["note"] = "別のプロセスが書いた値"
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    procs = [subprocess.Popen([sys.executable, str(CLI), "lint", str(d)], cwd=repo, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) for _ in range(8)]
    assert [p.wait() for p in procs] == [0] * 8
    after = state(d)  # 壊れた JSON なら ここで落ちる
    assert after["note"] == "別のプロセスが書いた値" and consent.valid(after["consent"])
    lint_ok(repo, d)
    assert state(d)["consent"] == after["consent"]
    assert not list(d.glob("*.lock")) and not list(d.glob(".state.json*"))  # ロック用のファイルや一時ファイルを spec のディレクトリに残さない


# --- R3: --by-advisor の承認し直しと、目的の spec の子の承認も、同じ起点を使う ---

def blocked_numbered(repo, slug="game", text=NUMBERED):
    """連番の ADR を指す spec を lint で通して人が承認し、block した後。相談役 2 本はこの後に起動する側で回す。"""
    d = init_spec(repo, slug)
    numbered_spec(repo, d)
    lint_ok(repo, d)
    user_says(repo)
    assert approve(repo, d).returncode == 0
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    return d


def by_advisor(repo, d):
    return run(repo, "approve", str(d), "--by", "連番を直した", "--by-advisor")


def test_by_advisor_reapproval_passes_after_only_the_adr_number_is_fixed(repo):
    d = blocked_numbered(repo)
    both_ran(asked=d)
    renumber(repo, d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_by_advisor_reapproval_refuses_a_text_change_or_an_unlinted_spec(repo):
    d = blocked_numbered(repo, "req")
    both_ran(asked=d)
    renumber(repo, d, NUMBERED.replace("横 1 列がそろったとき", "横 2 列がそろったとき"))
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout, out(r)
    assert state(d)["phase"] == "blocked"
    (repo / NEW).rename(repo / OLD)
    d = init_spec(repo, "nolint")  # lint を回さずに承認した spec は、連番だけの直しでも spec.md の最後の変更が起点
    numbered_spec(repo, d)
    user_says(repo)
    assert approve(repo, d).returncode == 0
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    both_ran(asked=d)
    renumber(repo, d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout, out(r)
    assert state(d)["phase"] == "blocked"


def numbered_child(repo, parent, slug="child"):
    d = child_spec(repo, parent, slug)
    (repo / OLD).write_text("# ADR: canvas で描く\n\n- 直し方: 要らなくする\n", encoding="utf-8")
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("docs/adr/2026-01-01-game.md", OLD), encoding="utf-8")
    return d


def test_child_queue_by_advisor_passes_after_only_the_adr_number_is_fixed(repo):
    parent = parent_goal(repo)
    d = numbered_child(repo, parent)
    lint_ok(repo, d)
    both_ran(asked=d)
    renumber(repo, d, (d / "spec.md").read_text(encoding="utf-8"))
    r = queue_by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "queued"


def test_child_queue_by_advisor_refuses_a_text_change_or_an_unlinted_spec(repo):
    parent = parent_goal(repo)
    d = numbered_child(repo, parent, "req")
    lint_ok(repo, d)
    both_ran(asked=d)
    renumber(repo, d, (d / "spec.md").read_text(encoding="utf-8").replace("横 1 列がそろったとき", "横 2 列がそろったとき"))
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout, out(r)
    assert state(d)["phase"] == "discovery"
    (repo / NEW).rename(repo / OLD)
    d = numbered_child(repo, parent, "nolint")  # lint を回していない子は、連番だけの直しでも spec.md の最後の変更が起点
    both_ran(asked=d)
    renumber(repo, d, (d / "spec.md").read_text(encoding="utf-8"))
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout, out(r)
    assert state(d)["phase"] == "discovery"


def test_lint_notes_and_exits_0_when_the_spec_directory_is_not_writable_and_leaves_no_tmp(repo):
    d = init_spec(repo)
    d.chmod(0o555)
    try:
        r = run(repo, "lint", str(d))
        assert r.returncode == 0, out(r)
        assert "lint: OK" in r.stdout and "NOTE:" in r.stdout and "Traceback" not in r.stdout + r.stderr, out(r)
        assert "consent" not in state(d)
        assert [p.name for p in d.iterdir() if p.name.startswith(".state.json.")] == []
    finally:
        d.chmod(0o755)


def test_lint_notes_and_exits_0_when_the_spec_directory_is_not_readable(repo):
    """R4: ディレクトリを開く os.open が PermissionError でも、NOTE を出して rc=0 で終わり、traceback を出さない。"""
    d = init_spec(repo)
    d.chmod(0o311)
    try:
        r = run(repo, "lint", str(d))
        assert r.returncode == 0, out(r)
        assert "lint: OK" in r.stdout and "NOTE:" in r.stdout and "Traceback" not in r.stdout + r.stderr, out(r)
    finally:
        d.chmod(0o755)
    assert "consent" not in state(d)


def test_goal_reports_an_error_without_traceback_when_the_spec_directory_is_not_readable(repo):
    """R4: goal.py の os.open も、読み取り権の無い spec のディレクトリ（0o311）で traceback を出さず、開けないことを ERROR で返す。"""
    parent = parent_goal(repo)
    parent.chmod(0o311)
    try:
        r = run(repo, "goal", str(parent))
    finally:
        parent.chmod(0o755)
    assert r.returncode == 1 and "ERROR" in r.stdout and "PermissionError" in r.stdout, out(r)
    assert "Traceback" not in r.stdout + r.stderr, out(r)
    assert state(parent)["phase"] == "discovery"


def test_lint_reports_an_error_without_traceback_when_spec_md_cannot_be_read(repo):
    """R4: r も x も無い spec のディレクトリ（0o000）では、lint は spec.md を読めないことを ERROR で返し、traceback を出さない。"""
    d = init_spec(repo)
    d.chmod(0)
    try:
        r = run(repo, "lint", str(d))
    finally:
        d.chmod(0o755)
    assert r.returncode == 1 and "ERROR" in r.stdout and "spec.md を読めない" in r.stdout and "PermissionError" in r.stdout, out(r)
    assert "Traceback" not in r.stdout + r.stderr, out(r)


def test_approve_refuses_a_spec_with_a_dependent_spec_line_without_queue_and_passes_once_the_line_is_removed(repo):
    """依る spec のある spec は --queue でしか承認できない（着手のときに lineup.py next が依る spec の先端に載せ替える）。"""
    d = init_spec(repo)
    with_line = GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: M").replace("- playbook: feature", "- playbook: feature\n- 依る spec: 2026-11-30-earlier")
    (d / "spec.md").write_text(with_line, encoding="utf-8")
    user_says(repo)
    refused = run(repo, "approve", str(d), "--by", "OK")
    assert refused.returncode != 0 and "--queue で承認する" in out(refused), out(refused)
    assert state(d)["phase"] == "discovery"
    (d / "spec.md").write_text(with_line.replace("\n- 依る spec: 2026-11-30-earlier", ""), encoding="utf-8")
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    assert state(d)["phase"] == "building"

