"""最小の版の配置を守らせる受入テスト（docs/specs/2026-12-23-minimal-autopilot/spec.md の R1・R3・R5）。

標準ライブラリと pytest だけを使う。conftest.py など、ほかのテストの部品には依存しない。
"""
import json
import re
import subprocess
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
WORKFLOW = REPO / ".github" / "workflows" / "test.yml"
LIMITS = PLUGIN / "tests" / "context-budget.json"

# 依頼の種類ごとの playbook。足すときはここに名前を書く
PLAYBOOKS = ["iac", "import", "refactor"]

PLUGIN_FILES = {
    ".claude-plugin/plugin.json",
    ".gitignore",
    "README.md",
    "commands/autopilot.md",
    "agents/autopilot-reviewer.md",
} | {f"references/{name}.md" for name in PLAYBOOKS}

TOTAL_KEY = "commands・agents・references の md の合計"
BUDGET_DOCS = [
    "CLAUDE.md",
    "plugins/spec-autopilot/README.md",
    "plugins/spec-autopilot/agents/autopilot-reviewer.md",
    "plugins/spec-autopilot/commands/autopilot.md",
] + [f"plugins/spec-autopilot/references/{name}.md" for name in PLAYBOOKS]
BUDGET_KEYS = set(BUDGET_DOCS) | {TOTAL_KEY}
EACH_CAP = 4000
TOTAL_CAP = 8000


def _chars(rel):
    return len((REPO / rel).read_text(encoding="utf-8"))


def _total_chars():
    total = 0
    for sub in ("commands", "agents", "references"):
        for p in sorted((PLUGIN / sub).glob("*.md")):
            total += len(p.read_text(encoding="utf-8"))
    return total


def _job_blocks(text):
    """jobs: の直下の job 名 -> その job の行（2 空白の字下げのキーで区切る）。"""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if re.fullmatch(r"jobs:\s*", l)), None)
    assert start is not None, "jobs: が無い"
    jobs, current = {}, None
    for line in lines[start + 1:]:
        if line.strip() and not line.startswith(" "):
            break  # 次の最上位キー
        m = re.fullmatch(r"  ([A-Za-z0-9_-]+):\s*", line)
        if m:
            current = m.group(1)
            jobs[current] = []
        elif current is not None:
            jobs[current].append(line)
    return jobs


def test_plugin_files_are_exactly_the_listed_ones_outside_tests():
    out = subprocess.run(["git", "ls-files", "-z", "--", "plugins/spec-autopilot/"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout
    prefix = "plugins/spec-autopilot/"
    tracked = {p[len(prefix):] for p in out.split("\0") if p}
    outside_tests = {p for p in tracked if not p.startswith("tests/")}
    assert outside_tests == PLUGIN_FILES, (
        f"足りない: {sorted(PLUGIN_FILES - outside_tests)} / 余分: {sorted(outside_tests - PLUGIN_FILES)}")


def test_command_and_reviewer_both_point_at_every_playbook():
    """作る側と評価役の両方が、置いてある playbook を過不足なく名指しする。"""
    command = (PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")
    pointed = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/references/([a-z-]+)\.md", command)
    assert sorted(pointed) == sorted(PLAYBOOKS), f"command が指す playbook: {pointed}"
    reviewer = (PLUGIN / "agents" / "autopilot-reviewer.md").read_text(encoding="utf-8")
    m = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/references/<([a-z・-]+)>\.md", reviewer)
    assert m and sorted(m.group(1).split("・")) == sorted(PLAYBOOKS), "評価役が指す playbook が違う"


def test_each_kind_is_named_in_the_same_words_in_all_three_places():
    """種類の言い方が、本文の索引・playbook の見出し・評価役で一致する（ずれると、1 つの依頼が 2 本に当たる）。"""
    command = (PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")
    reviewer = (PLUGIN / "agents" / "autopilot-reviewer.md").read_text(encoding="utf-8")
    kinds = dict(re.findall(r"^- (.+): `\$\{CLAUDE_PLUGIN_ROOT\}/references/([a-z-]+)\.md`$", command, re.M))
    assert sorted(kinds.values()) == sorted(PLAYBOOKS)
    for kind, name in kinds.items():
        title = (PLUGIN / "references" / f"{name}.md").read_text(encoding="utf-8").splitlines()[0]
        assert title.endswith(f": {kind}"), f"{name}.md の見出しが索引と違う: {title}"
        assert f"{kind}（{name}）" in reviewer, f"評価役の {name} の種類が索引と違う: {kind}"


def test_ci_job_is_a_single_test_job_running_all_plugin_tests():
    text = WORKFLOW.read_text(encoding="utf-8")
    jobs = _job_blocks(text)
    assert list(jobs) == ["test"], f"jobs の直下は test 1 つだけ: {list(jobs)}"
    body = "\n".join(jobs["test"])
    assert not re.search(r"^\s*(strategy|matrix):", body, re.M), "matrix（strategy）が無いこと"
    assert not re.search(r"^    name:", body, re.M), "job に別の name: を付けない"
    assert "python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto" in body
    assert "SPEC_AUTOPILOT_TEST_SHARD" not in text
    head = text.split("\njobs:")[0]
    assert re.search(r"^  pull_request:", head, re.M), "pull_request で起動する"
    assert re.search(r"^  push:\s*\n\s+branches:\s*\[\s*main\s*\]", head, re.M), "main への push で起動する"


def test_budget_names_are_exactly_the_listed_documents():
    limits = json.loads(LIMITS.read_text(encoding="utf-8"))
    assert set(limits) == BUDGET_KEYS, (
        f"足りない: {sorted(BUDGET_KEYS - set(limits))} / 余分: {sorted(set(limits) - BUDGET_KEYS)}")


def test_budget_names_limits_hold_the_actual_character_counts():
    limits = json.loads(LIMITS.read_text(encoding="utf-8"))
    counted = {rel: _chars(rel) for rel in BUDGET_DOCS}
    counted[TOTAL_KEY] = _total_chars()
    over = [f"{k}: {n} 字 > 上限 {limits.get(k)}" for k, n in counted.items()
            if k not in limits or n > limits[k]]
    assert not over, "字数が上限を超えるか、上限が無い:\n" + "\n".join(over)


def test_budget_names_caps_are_4000_each_and_8000_in_total():
    limits = json.loads(LIMITS.read_text(encoding="utf-8"))
    each = {k: limits.get(k) for k in BUDGET_DOCS if k.startswith("plugins/spec-autopilot/commands/")
            or k.startswith("plugins/spec-autopilot/agents/")}
    assert len(each) == 2 and all(v is not None and v <= EACH_CAP for v in each.values()), \
        f"commands・agents の 1 本ずつの上限は {EACH_CAP} 以下: {each}"
    assert limits.get(TOTAL_KEY) is not None and limits[TOTAL_KEY] <= TOTAL_CAP, \
        f"合計の上限は {TOTAL_CAP} 以下: {limits.get(TOTAL_KEY)}"
