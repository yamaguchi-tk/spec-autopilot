"""目的の spec の承認（approve --goal）を、入口（autopilot.py の CLI）から通して確かめる。
目的の spec を 1 回承認すると、大きさ L でも止まらず、目的として承認した記録だけが残る（phase は discovery のまま）。"""
import json
import subprocess
import sys
import time

import pytest

from test_advisor_approval import both_ran
from test_autopilot import GOOD_SPEC, PLUGIN, approved, existing_spec, init_spec, repo, run, state, stop_hook, user_says, write_files  # noqa: F401
from test_rollback import NIGHT_NOTES, night_mac
from test_size import six_changed_files

sys.path.insert(0, str(PLUGIN / "scripts"))
import goal  # noqa: E402

OVERNIGHT = PLUGIN / "scripts" / "overnight.py"


def large_goal(repo):
    """申告 L・変えるファイルが 6 つ以上の、既存の repo の目的の spec。"""
    d = existing_spec(repo, size="- 大きさ: L")
    six_changed_files(repo)
    return d


def goal_approve(repo, d, by="目的 OK", *extra, say=True):
    if say:
        user_says(repo, prompt=by)
    return run(repo, "approve", str(d), "--by", by, "--goal", *extra)


def test_approve_goal_records_the_goal_and_keeps_discovery_for_a_large_spec(repo):
    d = large_goal(repo)
    r = goal_approve(repo, d, "目的 OK")
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "discovery"
    assert s["goal"]["by"] == "目的 OK"
    assert isinstance(s["goal"]["at"], float)
    assert len(s["goal"]["scope_sha256"]) == 64
    assert not {"approved_at", "approved_by", "budget_min"} & set(s)


def lint_errors(repo, d):
    """CLI lint の ERROR の行だけ。"""
    r = run(repo, "lint", str(d))
    return [ln for ln in r.stdout.splitlines() if ln.startswith("ERROR")]


def test_lint_of_a_large_goal_spec_in_an_existing_repo_leaves_only_the_split_l_error(repo):
    errors = lint_errors(repo, large_goal(repo))
    assert len(errors) == 1 and "大きさ L の spec は 1 本のまま合意しない" in errors[0], errors


def test_lint_of_a_declared_large_goal_spec_in_a_new_repo_leaves_only_the_split_l_error(repo):
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: L"), encoding="utf-8")
    errors = lint_errors(repo, d)
    assert len(errors) == 1 and "大きさ L の spec は 1 本のまま合意しない" in errors[0], errors


def test_lint_l_error_names_the_goal_approval_as_the_way_to_keep_one_spec(repo):
    """L の ERROR は、分けるほかに、目的の spec として 1 本のまま `--goal` で承認する道も示す。"""
    errors = lint_errors(repo, large_goal(repo))
    assert len(errors) == 1 and "--goal" in errors[0], errors
    assert errors[0].index("（申告 L") < errors[0].index("目的の spec にするなら"), errors  # 数えた大きさは L の言い切りの直後


def test_lint_l_error_names_the_goal_approval_in_a_new_repo(repo):
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: L"), encoding="utf-8")
    errors = lint_errors(repo, d)
    assert len(errors) == 1 and "--goal" in errors[0], errors


def test_lint_l_error_does_not_name_the_goal_approval_when_the_stated_size_is_smaller(repo):
    """申告 M で数えると L の spec は、--goal の lint で申告の小ささの ERROR になるので、--goal を案内しない。"""
    d = existing_spec(repo, size="- 大きさ: M")
    six_changed_files(repo)
    errors = [e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]
    assert len(errors) == 1 and "--goal" not in errors[0], errors


def test_lint_l_error_does_not_name_the_goal_approval_for_a_spec_with_a_dependency(repo):
    """依る spec のある spec は --goal で承認できないので、L の ERROR は --goal を案内しない。"""
    d = large_goal(repo)
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- 大きさ: L", "- 大きさ: L\n- 依る spec: 2026-11-28-earlier"), encoding="utf-8")
    errors = [e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]
    assert len(errors) == 1 and "--goal" not in errors[0], errors


def test_lint_l_error_does_not_name_the_goal_approval_for_a_queued_spec(repo):
    """queued の spec（着手のときの数え直しも同じ）は --goal で承認できないので、L の ERROR は --goal を案内しない。"""
    d = large_goal(repo)
    f = d / "state.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    s["phase"] = "queued"
    f.write_text(json.dumps(s), encoding="utf-8")
    errors = [e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]
    assert len(errors) == 1 and "--goal" not in errors[0], errors


def queued_large(repo, queued_from):
    """申告 L・変えるファイルが 6 つ以上の spec を、queue に入れる前の phase が queued_from の queued にして返す。"""
    d = large_goal(repo)
    f = d / "state.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    s.update(phase="queued", queued_from=queued_from)
    f.write_text(json.dumps(s), encoding="utf-8")
    return d


def test_lint_does_not_stop_a_large_spec_requeued_after_a_block(repo):
    """block の後に承認し直して queue に入れた spec（queued_from が blocked）は、承認のときと同じく初回の合意に数えず、申告 L で止めない。"""
    d = queued_large(repo, "blocked")
    assert not [e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]


def test_lint_stops_a_large_spec_queued_from_discovery(repo):
    """壁打ちから queue に入れた spec（queued_from が discovery）は、今までどおり申告 L の ERROR を出す。"""
    d = queued_large(repo, "discovery")
    assert len([e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]) == 1


def test_lint_l_error_does_not_name_the_goal_approval_for_a_child_of_a_goal_spec(repo):
    """目的の spec の子は相談役で --queue 承認する前提なので、L の ERROR は --goal を案内しない。"""
    d = large_goal(repo)
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- 大きさ: L", "- 大きさ: L\n- 親 spec: 2026-11-28-parent\n- 親の要件: R1"), encoding="utf-8")
    errors = [e for e in lint_errors(repo, d) if "大きさ L の spec は 1 本のまま合意しない" in e]
    assert len(errors) == 1 and "--goal" not in errors[0], errors


def test_approve_without_goal_still_stops_a_large_spec(repo):
    d = large_goal(repo)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 1
    assert "大きさ L の spec は 1 本のまま合意しない" in r.stdout
    assert "goal" not in state(d)


def test_approve_goal_accepts_a_declared_large_spec_in_a_new_repo(repo):
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: L"), encoding="utf-8")
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 1
    r = goal_approve(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "discovery" and "goal" in state(d)


def test_approve_goal_still_stops_at_other_lint_errors(repo):
    d = large_goal(repo)
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- 予算:", "- 予算の行を消した:"), encoding="utf-8")
    r = goal_approve(repo, d)
    assert r.returncode == 1
    assert "予算が無い" in r.stdout
    assert "goal" not in state(d)


def test_approve_goal_needs_a_human_prompt_after_the_last_spec_change(repo):
    d = large_goal(repo)
    r = goal_approve(repo, d, say=False)
    assert r.returncode != 0
    assert "人の発言" in r.stdout + r.stderr
    assert "goal" not in state(d)


def test_approve_goal_refuses_to_combine_with_queue(repo):
    d = large_goal(repo)
    r = goal_approve(repo, d, "目的 OK", "--queue")
    assert r.returncode != 0
    assert "--goal" in r.stdout + r.stderr
    assert state(d)["phase"] == "discovery" and "goal" not in state(d)


def test_approve_goal_by_advisor_records_the_goal_with_the_advisor_mark(repo):
    """R1: --goal と --by-advisor の組は、人の発言なしに相談役 2 段の記録で目的として承認される。記録が無ければ承認されない。"""
    d = large_goal(repo)
    r = goal_approve(repo, d, "目的 OK", "--by-advisor", say=False)
    assert r.returncode != 0 and "goal" not in state(d)
    time.sleep(0.02)  # 記録の時刻はミリ秒に切り捨てるので、spec.md の mtime より前にならないよう離す
    both_ran(asked=d)
    r = goal_approve(repo, d, "目的 OK", "--by-advisor", say=False)
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "discovery" and s["goal"]["by"].startswith("相談役（fable-advisor・advice-checker 反証なし）: ")


def test_approve_goal_is_refused_after_the_spec_is_building(repo):
    d = approved(repo)
    r = goal_approve(repo, d)
    assert r.returncode != 0
    assert "phase=building" in r.stdout + r.stderr
    assert "goal" not in state(d)


def test_goal_spec_is_not_dispatched_and_the_stop_hook_releases_it(repo):
    """目的として承認しても、実装役の dispatch と自走（building）には入らない。"""
    d = large_goal(repo)
    assert goal_approve(repo, d).returncode == 0
    (d / "tasks.md").write_text("- [ ] T1: 規則 [R1, R2]\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(OVERNIGHT), "dispatch", str(d), "--task", "T1"], cwd=repo, capture_output=True, text=True,
                       env={**__import__("os").environ, "CLAUDE_CODE_SESSION_ID": "s1"}, timeout=60)
    assert r.returncode != 0
    assert "phase=discovery" in r.stdout + r.stderr
    assert "decision" not in json.loads(stop_hook(repo).stdout or "{}")


def test_record_keeps_what_another_process_wrote_after_the_caller_read_the_state(repo):
    """記録は書く直前に state.json を読み直し、goal のキーだけを足す（読み込み時の値を丸ごと書き戻さない）。"""
    d = init_spec(repo)
    stale = state(d)
    other = {**stale, "wait": {"reason": "別のプロセスが書いた", "at": 1.0}}
    (d / "state.json").write_text(json.dumps(other), encoding="utf-8")
    goal.record(d, "目的 OK", "a" * 64)
    s = state(d)
    assert s["wait"]["reason"] == "別のプロセスが書いた"
    assert s["goal"]["by"] == "目的 OK" and s["goal"]["scope_sha256"] == "a" * 64


def test_approve_goal_gives_every_night_note_for_a_30_minute_goal_spec(repo, tmp_path, monkeypatch):
    night_mac(tmp_path, monkeypatch)
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: L"), encoding="utf-8")  # 予算 30 分
    r = goal_approve(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert all(w in r.stdout for w in NIGHT_NOTES), r.stdout


def test_approve_without_goal_gives_no_night_note_for_the_same_30_minute_spec(repo, tmp_path, monkeypatch):
    night_mac(tmp_path, monkeypatch)
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not [w for w in NIGHT_NOTES if w in r.stdout], r.stdout


def test_lint_with_goal_flag_counts_errors_like_approve_goal_and_records_the_consent(repo):
    """R3: `lint <dir> --goal` は大きさ L を ERROR に数えず、ERROR が無ければ承認の中身を記録する。"""
    d = large_goal(repo)
    plain = run(repo, "lint", str(d))
    assert plain.returncode == 1 and "consent" not in state(d)
    r = run(repo, "lint", str(d), "--goal")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ERROR" not in r.stdout
    assert len(state(d)["consent"]["sha256"]) == 64


# --- cna-6: lint --goal は approve --goal が人の発言のほかの理由で断る検査を、同じ spec に全部 ERROR として出す ---

def lint_goal_errors(repo, d):
    r = run(repo, "lint", str(d), "--goal")
    return r.returncode, [ln for ln in r.stdout.splitlines() if ln.startswith("ERROR")]


def edit_spec(d, old, new):
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_lint_goal_errors_for_a_dependent_spec_like_approve_and_passes_once_the_line_is_removed(repo):
    d = large_goal(repo)
    edit_spec(d, "- 大きさ: L", "- 大きさ: L\n- 依る spec: 2026-11-30-earlier")
    code, errors = lint_goal_errors(repo, d)
    assert code == 1 and any("--queue で承認する" in e for e in errors), errors
    user_says(repo, prompt="目的 OK")
    refused = run(repo, "approve", str(d), "--by", "目的 OK", "--goal")
    assert refused.returncode != 0 and "--queue で承認する" in refused.stdout + refused.stderr
    edit_spec(d, "\n- 依る spec: 2026-11-30-earlier", "")
    code, errors = lint_goal_errors(repo, d)
    assert code == 0 and not errors, errors
    assert goal_approve(repo, d).returncode == 0


@pytest.mark.parametrize("adr_line, phrase", [
    ("", "先頭に `- ADR:"),
    ("- ADR: docs/adr/2026-01-01-missing.md\n\n", "2026-01-01-missing.md が無い"),
])
def test_lint_goal_errors_for_a_missing_adr_like_approve_and_passes_once_it_is_fixed(repo, adr_line, phrase):
    d = large_goal(repo)
    good = (d / "spec.md").read_text(encoding="utf-8")
    edit_spec(d, "- ADR: docs/adr/2026-01-01-game.md\n\n", adr_line)
    code, errors = lint_goal_errors(repo, d)
    assert code == 1 and any(phrase in e for e in errors), errors
    user_says(repo, prompt="目的 OK")
    refused = run(repo, "approve", str(d), "--by", "目的 OK", "--goal")
    assert refused.returncode != 0 and phrase in refused.stdout + refused.stderr
    (d / "spec.md").write_text(good, encoding="utf-8")
    code, errors = lint_goal_errors(repo, d)
    assert code == 0 and not errors, errors
    assert goal_approve(repo, d).returncode == 0


def test_lint_goal_errors_for_a_small_spec_without_a_prototype_but_plain_lint_only_notes_it(repo):
    d = existing_spec(repo)  # 大きさ S・試作の差分なし
    plain = run(repo, "lint", str(d))
    assert plain.returncode == 0 and "試作の差分がまだ無い" in plain.stdout, plain.stdout
    code, errors = lint_goal_errors(repo, d)
    assert code == 1 and any("試作の差分が無い" in e for e in errors), errors
    user_says(repo, prompt="目的 OK")
    refused = run(repo, "approve", str(d), "--by", "目的 OK", "--goal")
    assert refused.returncode != 0 and "試作の差分が無い" in refused.stdout + refused.stderr


@pytest.mark.parametrize("phase", ["building", "done"])
def test_lint_goal_errors_for_a_spec_that_is_not_in_discovery(repo, phase):
    from test_autopilot import done_spec
    d = done_spec(repo) if phase == "done" else approved(repo)
    assert state(d)["phase"] == phase
    code, errors = lint_goal_errors(repo, d)
    assert code == 1 and any("discovery" in e for e in errors), errors


def test_lint_goal_with_queue_is_refused_like_approve_goal_with_queue(repo):
    d = large_goal(repo)
    user_says(repo, prompt="目的 OK")
    refused = run(repo, "approve", str(d), "--by", "目的 OK", "--goal", "--queue")
    linted = run(repo, "lint", str(d), "--goal", "--queue")
    assert refused.returncode != 0 and linted.returncode != 0
    assert "--goal は --queue" in refused.stdout + refused.stderr
    assert "--goal は --queue" in linted.stdout + linted.stderr
