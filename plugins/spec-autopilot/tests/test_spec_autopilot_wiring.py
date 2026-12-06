"""spec-autopilot の配線を確かめる。

- manifest と marketplace.json の name・description がそろっている
- command と段のファイル（references/stages/*.md）が `references/<名前>.md` の形で指すファイルが、plugin の中に実在する
"""
import json
import re
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
MANIFEST = PLUGIN / ".claude-plugin" / "plugin.json"
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"
COMMANDS = sorted((PLUGIN / "commands").glob("*.md"))
STAGES = sorted((PLUGIN / "references" / "stages").glob("*.md"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_has_semver_and_name():
    manifest = _load(MANIFEST)
    assert manifest["name"] == "spec-autopilot"
    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", manifest["version"])


def test_marketplace_entry_matches_manifest():
    market = _load(MARKETPLACE)
    entries = [p for p in market["plugins"] if p["name"] == "spec-autopilot"]
    assert len(entries) == 1, "marketplace.json に spec-autopilot がちょうど 1 件ない"
    entry = entries[0]
    assert entry["source"] == "./plugins/spec-autopilot"
    assert entry["description"] == _load(MANIFEST)["description"]


def test_commands_exist():
    assert COMMANDS, "commands/ に command が無い"


@pytest.mark.parametrize("command", COMMANDS + STAGES, ids=lambda p: p.name)
def test_referenced_files_exist(command):
    refs = set(re.findall(r"references/[A-Za-z0-9_/-]+\.md", command.read_text(encoding="utf-8")))
    if command.name == "autopilot.md":
        assert refs, f"{command.name} が references/ を 1 つも指していない"
    missing = sorted(r for r in refs if not (PLUGIN / r).is_file())
    assert not missing, f"{command.name} が指す実在しないファイル: {missing}"


def test_agree_section_is_a_stage_file_and_the_router_keeps_only_the_heading_and_the_read_line():
    router = (PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")
    assert "\n## B. 合意\n\n`references/stages/b-agree.md` を読む。\n\n## C. 自走\n" in router
    lines = (PLUGIN / "references" / "stages" / "b-agree.md").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("段のファイル（B. 合意）。振り分け役 `commands/autopilot.md` の同じ見出しから読む。")
    assert lines[2] == "## B. 合意"
    assert [l[:2] for l in lines if re.match(r"\d\. ", l)] == ["1.", "2.", "3.", "4.", "5."]


def test_watch_py_names_the_stage_file_that_holds_the_overnight_premise():
    doc = (PLUGIN / "scripts" / "watch.py").read_text(encoding="utf-8").split('"""')[1]
    assert "references/stages/b-agree.md の夜通しの前提" in doc
    assert "commands/autopilot.md の夜通しの前提" not in doc
    stage = (PLUGIN / "references" / "stages" / "b-agree.md").read_text(encoding="utf-8")
    assert "**夜通しの前提（見回り役）**" in stage


def test_build_section_is_two_stage_files_and_the_router_keeps_only_the_heading_and_the_read_line():
    router = (PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")
    assert ("\n## C. 自走\n\n`references/stages/c-build.md` を読む（done の後の直しと行き詰まりは `references/stages/c-after-done.md`）。\n\n## 中断") in router
    build = (PLUGIN / "references" / "stages" / "c-build.md").read_text(encoding="utf-8").splitlines()
    assert build[0].startswith("段のファイル（C. 自走）。振り分け役 `commands/autopilot.md` の同じ見出しから読む。")
    assert build[2] == "## C. 自走"
    assert [l[:2] for l in build if re.match(r"\d\. ", l)] == ["1.", "2.", "3.", "4.", "5.", "6."]
    assert not [l for l in build if l.startswith("### ")]
    after = (PLUGIN / "references" / "stages" / "c-after-done.md").read_text(encoding="utf-8").splitlines()
    assert after[0].startswith("段のファイル（C. 自走の done の後の直しと行き詰まり、目的の spec の子の区切り）。振り分け役 `commands/autopilot.md` の同じ見出しから読む。")
    assert [l for l in after if l.startswith("#")] == ["### done の後に直しを頼まれたとき", "### 行き詰まり", "### 目的の spec の子の区切りで会話を軽くする"]


def test_after_pr_and_dead_end_name_the_stage_file_that_holds_c():
    after_pr = (PLUGIN / "references" / "after-pr.md").read_text(encoding="utf-8")
    dead_end = (PLUGIN / "references" / "dead-end.md").read_text(encoding="utf-8")
    assert after_pr.count("`references/stages/c-build.md` の C の 5") == 2
    assert dead_end.count("`references/stages/c-build.md` の C の 3") == 1
    assert "`commands/autopilot.md` の C の" not in after_pr + dead_end
    stage = (PLUGIN / "references" / "stages" / "c-build.md").read_text(encoding="utf-8")
    assert re.search(r"^5\. \*\*PR\*\*", stage, re.M) and re.search(r"^3\. \*\*評価", stage, re.M)


def test_return_and_light_sections_are_stage_files_and_the_router_keeps_only_the_headings_and_the_read_lines():
    router = (PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")
    assert "\n## 中断・引き継ぎ・compaction の後の再開\n\n`references/stages/return.md` を読む。\n\n## L. 軽量フロー（人との spec 合意を省く）\n\n`references/stages/light.md` を読む。\n\n## 人に戻るとき\n\n`references/stages/return.md` を読む。\n" in router
    ret = (PLUGIN / "references" / "stages" / "return.md").read_text(encoding="utf-8").splitlines()
    assert ret[0].startswith("段のファイル（中断・引き継ぎ・compaction の後の再開と、人に戻るとき）。振り分け役 `commands/autopilot.md` の同じ見出しから読む。")
    assert "references/stages/c-after-done.md" in ret[0]
    assert [l for l in ret if l.startswith("#")] == ["## 中断・引き継ぎ・compaction の後の再開", "## 人に戻るとき"]
    assert [l[:2] for l in ret if re.match(r"\d\. ", l)] == ["1.", "2.", "3.", "4.", "5."]
    light = (PLUGIN / "references" / "stages" / "light.md").read_text(encoding="utf-8").splitlines()
    assert light[0].startswith("段のファイル（L. 軽量フロー）。振り分け役 `commands/autopilot.md` の同じ見出しから読む。")
    assert [l for l in light if l.startswith("#")] == ["## L. 軽量フロー（人との spec 合意を省く）"]
    assert [l[:2] for l in light if re.match(r"\d\. ", l)] == ["1.", "2.", "3.", "4.", "5."]


ASKING_SENTENCE = (
    "人に問うのは、(a) 答えを人しか持たない事実、(b) 利用者の規則が 1 操作ごとに求める操作の許可（マージ・デプロイ・apply・破壊的な削除など）、"
    "(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる。要件の数・範囲・合格の条件・非目標のどれかが承認時より狭まるか広がるか）の 3 つだけで、"
    "答えで作るものが変わる問いに限る。"
)


def _ref(*parts):
    return (PLUGIN / "references" / Path(*parts)).read_text(encoding="utf-8")


def test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it():
    asking = _ref("principles", "asking.md")
    assert asking.splitlines()[0].startswith("原則のファイル。")
    assert "references/stages/prepare-a.md" in asking.splitlines()[0] and "references/stages/return.md" in asking.splitlines()[0]
    assert asking.count(ASKING_SENTENCE) == 1
    assert sum(_ref("stages", f.name).count("(a) 答えを人しか持たない事実") for f in STAGES) == 0
    prepare = _ref("stages", "prepare-a.md")
    assert "2. 問いは 1 回に 1 つ。人に問う範囲は原則の `references/principles/asking.md` に従う。それ以外の迷いは、4 のとおり価値観で決める。" in prepare
    ret = _ref("stages", "return.md")
    assert "この 1 通で人に問うのは、原則の `references/principles/asking.md` の範囲に当たる点だけにする。それ以外の迷いは、SessionStart の相談役の規則で決める。" in ret
    assert "人に問わず" not in ret  # 規則は、反証ありで自走していないときは人に問う


def test_no_confirmation_sentence_lives_only_in_no_waiting_md_and_c_build_points_to_it():
    no_waiting = _ref("principles", "no-waiting.md")
    assert no_waiting.splitlines()[0].startswith("原則のファイル。")
    assert "references/stages/c-build.md" in no_waiting.splitlines()[0]
    assert no_waiting.count("ここからは人に確認しない。") == 1
    assert sum(_ref("stages", f.name).count("ここからは人に確認しない") for f in STAGES) == 0
    build = _ref("stages", "c-build.md")
    assert "## C. 自走\n\n原則の `references/principles/no-waiting.md` に従う。implementer と reviewer（評価役）の agent は" in build
    # 自走に固有の価値観で決める手順と、段に固有の「待たず」の文は段のファイルに残る
    assert "(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる）は、検証役が反証なしでも自走で決めず" in build
    assert "見つけるのを待たず" in _ref("stages", "prepare-a.md")
    assert "次のレビューを待たずに" in build


def test_map_has_a_row_for_each_moved_hr6_sentence_with_an_existing_destination():
    map_md = (REPO / "docs" / "specs" / "2026-12-02-handbook-router" / "map.md").read_text(encoding="utf-8")
    section = map_md.split("## hr-6 T2:", 1)[1]
    rows = [l for l in section.splitlines() if l.startswith("| ") and not l.startswith("| 旧版") and not l.startswith("|---")]
    assert len(rows) == 3
    for row in rows:
        dest = row.split("|")[3]
        m = re.search(r"(references/principles/[\w-]+\.md|references/stages/[\w-]+\.md):(\d+)", dest)
        assert m, row
        lines = (PLUGIN / m.group(1)).read_text(encoding="utf-8").splitlines()
        assert 1 <= int(m.group(2)) <= len(lines), row


def test_light_py_and_readme_name_the_stage_file_that_holds_l():
    script = (PLUGIN / "scripts" / "light.py").read_text(encoding="utf-8")
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert "（references/stages/light.md）" in script and "commands/autopilot.md の L" not in script
    assert "`references/stages/light.md`" in readme and "`commands/autopilot.md` の「L. 軽量フロー」" not in readme


def test_hooks_json_points_to_existing_scripts():
    hooks = _load(PLUGIN / "hooks" / "hooks.json")["hooks"]
    commands = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert commands, "hooks.json に hook が無い"
    for command in commands:
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", command):
            assert (PLUGIN / rel).is_file(), f"hooks.json が指す {rel} が無い"


def test_cli_messages_point_to_existing_command_sections():
    """CLI の案内が指す /autopilot の節が、command の見出しにある。"""
    # 案内の文は autopilot.py のほか、移した先（outside.py・out.py など）にもある。scripts 全体を読む
    names = {n for f in sorted((PLUGIN / "scripts").glob("*.py")) for n in re.findall(r"/autopilot の「([^」]+)」", f.read_text(encoding="utf-8"))}
    assert names, "scripts に /autopilot の節を指す案内が無い"
    # 見出しは振り分け役と段のファイル（references/stages/*.md）の両方にある
    texts = [(PLUGIN / "commands" / "autopilot.md").read_text(encoding="utf-8")] + [p.read_text(encoding="utf-8") for p in STAGES]
    heads = {m.strip() for t in texts for m in re.findall(r"^#+ (?:[A-Z0-9]+\. )?(.+)$", t, re.M)}
    assert not names - heads, f"見出しに無い節: {sorted(names - heads)}"


def test_version_is_raised_past_0_1_38():
    """範囲: plugin.json の版数を 0.1.39 に上げ、前の版を超えたことだけを確かめる
    想定する脅威: 事故（版数の上げ忘れ・下げ間違い）だけ
    やらないこと: marketplace.json と挙動を変えること"""
    v = _load(MANIFEST)["version"]
    assert tuple(int(x) for x in v.split(".")) > (0, 1, 38)


def test_setup_command_exists_and_its_ladder_commands_run(tmp_path):
    """commands/setup.md は ladder.py のコマンドを書き、<...> を含まない行は一時の置き場でそのまま通る。"""
    import os
    import shlex
    import subprocess
    import sys

    setup = PLUGIN / "commands" / "setup.md"
    assert setup.is_file(), "commands/setup.md が無い"
    text = setup.read_text(encoding="utf-8")
    cmds = re.findall(r'^python3 "\$\{CLAUDE_PLUGIN_ROOT\}/scripts/ladder\.py" ([^\n<>]+)$', text, re.M)
    assert any(c.split()[0] == "show" for c in cmds), "setup.md に ladder.py show の行が無い"
    env = {**os.environ, "SPEC_AUTOPILOT_HOME": str(tmp_path), "CLAUDE_CODE_SESSION_ID": "wiring-session-1"}
    for c in cmds:
        r = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "ladder.py"), *shlex.split(c)], env=env, capture_output=True, text=True)
        assert r.returncode == 0, f"{c}: {r.stdout}{r.stderr}"


def _setup_options(rungs, default, cur):
    """commands/setup.md 手順 2 の選択肢の作り方を写したもの。"""
    opts = [f"今のまま（{cur}）"]
    if cur == default:
        return opts + [r for r in rungs if r != cur]
    return opts + [f"既定に戻す（{default}）"] + [r for r in rungs if r not in (cur, default)]


@pytest.mark.parametrize("role", ["実装", "評価", "相談", "検証", "照合"])
def test_setup_options_fit_ask_user_question_limit_for_every_current_rung(role, tmp_path):
    """show の受ける段と既定から作る選択肢は、今の段がどれでも 2〜4 個で、受ける段のどれにも届く。"""
    import os
    import subprocess
    import sys

    env = {**os.environ, "SPEC_AUTOPILOT_HOME": str(tmp_path)}
    out = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "ladder.py"), "show"], env=env, capture_output=True, text=True).stdout
    m = re.search(rf"^{role}: 受ける段 (\S+) / 既定 (\S+) /", out, re.M)
    assert m, out
    rungs, default = m.group(1).split("・"), m.group(2)
    for cur in rungs:
        opts = _setup_options(rungs, default, cur)
        assert 2 <= len(opts) <= 4, f"{role} 今 {cur}: {opts}"
        reach = {cur, *(r for r in rungs if r in opts), *([default] if cur != default else [])}
        assert reach == set(rungs), f"{role} 今 {cur}: {opts}"


def test_setup_command_writes_every_role_with_a_flag_ladder_setup_takes_and_resets_every_role(tmp_path):
    """setup.md が書く setup の旗は ladder.py setup が受ける旗の全部（5 つの役）で、show の役の全部を reset で戻せる。"""
    import os
    import subprocess
    import sys

    text = (PLUGIN / "commands" / "setup.md").read_text(encoding="utf-8")
    env = {**os.environ, "SPEC_AUTOPILOT_HOME": str(tmp_path)}
    ladder = [sys.executable, str(PLUGIN / "scripts" / "ladder.py")]
    helptext = subprocess.run([*ladder, "setup", "-h"], env=env, capture_output=True, text=True).stdout
    taken = set(re.findall(r"--(?!reset|help|session)([a-z-]+)", helptext))
    lines = re.findall(r'^python3 "\$\{CLAUDE_PLUGIN_ROOT\}/scripts/ladder\.py" setup ([^\n]+)$', text, re.M)
    used = {f for ln in lines for f in re.findall(r"--(?!reset|session)([a-z-]+)", ln)}
    assert taken == {"impl", "review", "advisor", "checker", "spec-checker"}
    assert used == taken, f"setup.md の旗: {sorted(used)} / setup が受ける旗: {sorted(taken)}"
    show = subprocess.run([*ladder, "show"], env=env, capture_output=True, text=True).stdout
    roles = re.findall(r"^(\S+): 受ける段", show, re.M)
    assert len(roles) == 5
    for role in roles:
        assert f"--reset {role}" in text, f"setup.md に --reset {role} が無い"


def test_setup_command_writes_session_overrides_with_session_flag_and_resets_them_per_role(tmp_path):
    """setup.md は `setup --session` の旗の行と、役ごとの `--session --reset` を持ち、--session の行は今のセッションのファイルだけを変える。"""
    import os
    import subprocess
    import sys

    text = (PLUGIN / "commands" / "setup.md").read_text(encoding="utf-8")
    lines = re.findall(r'^python3 "\$\{CLAUDE_PLUGIN_ROOT\}/scripts/ladder\.py" (setup [^\n]*--session[^\n]*)$', text, re.M)
    assert any("--advisor" in ln and "--reset" not in ln for ln in lines), "setup.md に setup --session の旗の行が無い"
    for role in ["実装", "評価", "相談", "検証", "照合"]:
        assert f"--session --reset {role}" in text, f"setup.md に --session --reset {role} が無い"
    assert "--session --reset" in text
    env = {**os.environ, "SPEC_AUTOPILOT_HOME": str(tmp_path), "CLAUDE_CODE_SESSION_ID": "wiring-session-2"}
    ladder = [sys.executable, str(PLUGIN / "scripts" / "ladder.py")]
    r = subprocess.run([*ladder, "setup", "--session", "--advisor", "opus-high"], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (tmp_path / "models.md").exists()
    assert (tmp_path / "sessions" / "wiring-session-2.models.md").is_file()
    show = subprocess.run([*ladder, "show"], env=env, capture_output=True, text=True).stdout
    assert re.search(r"^相談: .*このセッション opus-high", show, re.M), show


def test_session_start_points_to_c_exception_file_with_the_c_exception():
    import importlib.util
    spec = importlib.util.spec_from_file_location("session_start_c", PLUGIN / "hooks" / "session_start.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.C_EXCEPTION_FILE == PLUGIN / "references" / "c-exception.md"
    assert mod.C_EXCEPTION_FILE.is_file() and str(mod.C_EXCEPTION_FILE) in mod.ADVISE
    assert "## (c) の例外" in mod.C_EXCEPTION_FILE.read_text(encoding="utf-8")


def test_c_build_and_readme_point_to_the_file_the_hook_points_to():
    import importlib.util
    spec = importlib.util.spec_from_file_location("session_start_c2", PLUGIN / "hooks" / "session_start.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rel = mod.C_EXCEPTION_FILE.relative_to(PLUGIN).as_posix()
    c_build = _ref("stages", "c-build.md")
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert re.search(r"守りの側に強めるだけの直しの例外は `([^`]+)`", c_build).group(1) == rel
    line = next(l for l in readme.splitlines() if "目的を変える決定は、反証なしでも" in l)
    assert re.findall(r"（`([^`]+)`）", line)[-1] == rel
