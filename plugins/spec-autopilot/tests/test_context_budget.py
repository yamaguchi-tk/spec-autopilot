"""文書の字数の上限（tests/context-budget.json）と、CLAUDE.md の「## 原則」の節。

対象は、root の CLAUDE.md、plugins/spec-autopilot/ の下で git が追う .md、SessionStart の hook が全セッションに入れる文。
字数は Python の文字数。上限を上げるときは、同じ PR で JSON を書き換え、PR 本文に理由を書く。
"""
import importlib.util
import json
import re
import subprocess
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
LIMITS = PLUGIN / "tests" / "context-budget.json"
HOOK_KEY = "SessionStart hook (ADVISE + HEADER + OTHERS)"


def _tracked_docs():
    out = subprocess.run(["git", "ls-files", "-z", "--", "CLAUDE.md", "plugins/spec-autopilot/*.md"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout
    return sorted(p for p in out.split("\0") if p)


def _hook_text():
    spec = importlib.util.spec_from_file_location("session_start_for_budget", PLUGIN / "hooks" / "session_start.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return (mod.ADVISE + mod.HEADER + mod.OTHERS).replace(str(PLUGIN), "<plugin>")


def counts():
    result = {p: len((REPO / p).read_text(encoding="utf-8")) for p in _tracked_docs()}
    result[HOOK_KEY] = len(_hook_text())
    return result


def over_limit(counted, limits):
    return [f"{name}: {n} 字 > 上限 {limits[name]} 字" for name, n in sorted(counted.items()) if name in limits and n > limits[name]]


def name_diff(counted, limits):
    return ([f"上限が無い: {n}" for n in sorted(set(counted) - set(limits))]
            + [f"今は無い: {n}" for n in sorted(set(limits) - set(counted))])


def test_every_document_is_within_its_limit():
    problems = over_limit(counts(), json.loads(LIMITS.read_text(encoding="utf-8")))
    assert not problems, "字数が上限を超えた（削るか、JSON の上限を上げて PR 本文に理由を書く）:\n" + "\n".join(problems)


def test_limits_json_and_targets_have_the_same_names():
    problems = name_diff(counts(), json.loads(LIMITS.read_text(encoding="utf-8")))
    assert not problems, "対象と上限のキーが合わない:\n" + "\n".join(problems)


def test_over_limit_message_names_the_file_chars_and_limit():
    assert over_limit({"CLAUDE.md": 101, "a.md": 5}, {"CLAUDE.md": 100, "a.md": 5}) == ["CLAUDE.md: 101 字 > 上限 100 字"]


def test_name_diff_names_both_a_new_file_and_a_stale_key():
    assert name_diff({"new.md": 1, "kept.md": 1}, {"kept.md": 1, "gone.md": 1}) == ["上限が無い: new.md", "今は無い: gone.md"]


def test_hook_text_is_counted_without_the_install_path():
    assert str(PLUGIN) not in _hook_text() and "<plugin>" in _hook_text()


def test_claude_md_opens_with_a_principles_section_of_at_most_five_lines():
    lines = (REPO / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    start = lines.index("## 原則")
    assert start <= 2, "「## 原則」が先頭の節ではない"
    rest = lines[start + 1:]
    end = next((i for i, l in enumerate(rest) if re.match(r"## ", l)), len(rest))
    body = [l for l in rest[:end] if l.strip()]
    assert 1 <= len(body) + 1 <= 5, f"原則の節は見出しを含め 5 行以内: {len(body) + 1} 行"
