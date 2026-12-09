"""overnight.py dispatch が dispatches[] の行に、渡した agent の定義の model と effort を残すこと（Issue 33）を、入口から確かめる。"""
import re
import sys

import pytest

from test_autopilot import PLUGIN, implementer_ran, repo, state  # noqa: F401（repo は fixture）
from test_overnight import dispatched_and_committed, full_spec, night
from test_prototype_gate import draft, dispatch

sys.path.insert(0, str(PLUGIN / "scripts"))
import overnight  # noqa: E402

BASE_KEYS = {"base", "tasks", "reqs", "agent", "at", "session"}
TASKS = "- [ ] T1: 規則 [R1, R2]\n"


def frontmatter(agent):
    """agents/<agent>.md の frontmatter から (model, effort) を読む（値を書き写さない）。"""
    text = (PLUGIN / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?\n)---\n", text, re.S).group(1)
    return tuple(re.search(rf"^{k}: *(\S+)", head, re.M).group(1) for k in ("model", "effort"))


def test_dispatch_records_the_model_and_effort_of_the_agent_definition(repo):
    d = full_spec(repo)
    (d / "tasks.md").write_text(TASKS, encoding="utf-8")
    r = night(repo, "dispatch", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    row = state(d)["dispatches"][-1]
    assert (row["model"], row["effort"]) == frontmatter(row["agent"])
    assert set(row) == BASE_KEYS | {"model", "effort"}  # R3: 差は model と effort だけ


def test_a_prototype_dispatch_row_also_records_model_and_effort(repo):
    d = draft(repo)
    r = dispatch(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    row = state(d)["dispatches"][-1]
    assert (row["model"], row["effort"]) == frontmatter(row["agent"])
    assert set(row) == BASE_KEYS | {"model", "effort", "prototype"}


@pytest.mark.parametrize("case, content, want", [
    ("missing", None, (None, None)),
    ("not_utf8", b"---\nmodel: sonnet\neffort: high\n---\n\xff\xfe\x80\n", (None, None)),
    ("no_effort_line", "---\nname: x\nmodel: sonnet\n---\n\n本文\n".encode(), ("sonnet", None)),
])
def test_dispatch_records_null_and_does_not_refuse_when_the_definition_lacks_values(repo, tmp_path, monkeypatch, capsys,
                                                                                    case, content, want):
    d = full_spec(repo)
    (d / "tasks.md").write_text(TASKS, encoding="utf-8")
    agents = tmp_path / "agents"
    agents.mkdir()
    if content is not None:
        (agents / "autopilot-implementer.md").write_bytes(content)
    monkeypatch.setattr(overnight, "AGENTS", agents)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert overnight.main(["dispatch", str(d), "--task", "T1"]) == 0, capsys.readouterr().out
    row = state(d)["dispatches"][-1]
    assert (row["model"], row["effort"]) == want
    assert set(row) == BASE_KEYS | {"model", "effort"}


def test_handoff_refuses_with_definition_none_when_the_definition_is_not_utf8(repo, tmp_path, monkeypatch, capsys):
    d = dispatched_and_committed(repo)
    implementer_ran()  # 定義が読める間に、実装役の起動の記録を書く
    agents = tmp_path / "agents"
    agents.mkdir()
    (agents / "autopilot-implementer.md").write_bytes(b"---\nmodel: sonnet\n---\n\xff\xfe\n")
    monkeypatch.setattr(overnight, "AGENTS", agents)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert overnight.main(["handoff", str(d), "--task", "T1"]) == 1
    assert "定義は None" in capsys.readouterr().out
