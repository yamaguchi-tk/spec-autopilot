"""文書の字数の上限（tests/context-budget.json）と、CLAUDE.md の「## 原則」の節。

対象は、root の CLAUDE.md と、plugins/spec-autopilot/ の下で git が追う .md。
字数は Python の文字数。上限を超えないことは test_minimal_layout.py、上限が字数に近いことは test_slim_prose.py が見る。上限を上げるときは、同じ PR で JSON を書き換え、PR 本文に理由を書く。
"""
import re
import subprocess
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
LIMITS = PLUGIN / "tests" / "context-budget.json"
TOTAL_KEY = "commands・agents・references の md の合計"
BUDGETED = re.compile(r"^plugins/spec-autopilot/(?:commands|agents|references)/")


def _tracked_docs():
    out = subprocess.run(["git", "ls-files", "-z", "--", "CLAUDE.md", "plugins/spec-autopilot/*.md"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout
    return sorted(p for p in out.split("\0") if p)


def counts():
    result = {p: len((REPO / p).read_text(encoding="utf-8")) for p in _tracked_docs()}
    result[TOTAL_KEY] = sum(n for p, n in result.items() if BUDGETED.match(p))
    return result


def test_claude_md_opens_with_a_principles_section_of_at_most_five_lines():
    lines = (REPO / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    start = lines.index("## 原則")
    assert start <= 2, "「## 原則」が先頭の節ではない"
    rest = lines[start + 1:]
    end = next((i for i, l in enumerate(rest) if re.match(r"## ", l)), len(rest))
    body = [l for l in rest[:end] if l.strip()]
    assert 1 <= len(body) + 1 <= 5, f"原則の節は見出しを含め 5 行以内: {len(body) + 1} 行"
