"""scripts の import の向き（deploy.py・stages.py が autopilot.py に依らない下の層になっている）を、ast で確かめる。
輪を importlib・変数の `__import__`・`sys.modules` に替えて道具に見えなくする形も落とす。"""
import ast
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
MODULES = {p.stem for p in SCRIPTS.glob("*.py")}
BELOW = ("deploy.py", "stages.py")


def tree(name):
    return ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))


def imported(t):
    """関数の中の import と、名前が文字列の `__import__("x")` を含む、import する scripts のモジュール。"""
    out = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            out.add(n.module.split(".")[0])
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "__import__" and n.args:
            a = n.args[0]
            out.add(a.value.split(".")[0] if isinstance(a, ast.Constant) and isinstance(a.value, str) else "<dynamic>")
    return out


def in_cycle():
    """import の輪（2 つ以上のモジュールが互いに届く）に入る scripts のモジュール。"""
    graph = {m: imported(tree(f"{m}.py")) & MODULES - {m} for m in MODULES}
    reach = {}
    for m in graph:
        seen, todo = set(), list(graph[m])
        while todo:
            x = todo.pop()
            if x not in seen:
                seen.add(x)
                todo += graph[x]
        reach[m] = seen
    return {m for m in graph if any(m in reach[o] for o in reach[m])}


def test_deploy_and_stages_do_not_import_autopilot_even_inside_functions():
    for name in BELOW:
        t = tree(name)
        assert "autopilot" not in imported(t), name
        assert not {"importlib", "<dynamic>"} & imported(t), name


def test_deploy_and_stages_have_no_autopilot_reference_or_sys_modules():
    for name in BELOW:
        for n in ast.walk(tree(name)):
            assert not (isinstance(n, ast.Name) and n.id == "autopilot"), f"{name}:{n.lineno}"
            assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"{name}:{n.lineno}"


def test_stages_functions_take_no_module_and_nobody_passes_one():
    for n in ast.walk(tree("stages.py")):
        if isinstance(n, ast.FunctionDef):
            assert not {a.arg for a in n.args.args} & {"autopilot", "ap"}, f"stages.{n.name}"
    for name in ("deploy.py", "autopilot.py"):
        for n in ast.walk(tree(name)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "stages":
                for a in n.args:
                    assert not (isinstance(a, ast.Name) and a.id in ("autopilot", "ap")), f"{name}:{n.lineno}"
                    assert "modules" not in ast.dump(a), f"{name}:{n.lineno}"


def test_stages_imports_only_carry_among_scripts():
    assert imported(tree("stages.py")) & MODULES == {"carry"}


def test_deploy_preflight_and_stages_are_outside_the_import_cycle():
    assert not {"deploy", "preflight", "stages"} & in_cycle()


def test_autopilot_uses_stages_for_the_moved_helpers():
    names = {"section", "classify", "requirement_lines", "requirements", "repo_root", "git_lines", "stated_size"}
    top = {"REQ", "COMMENT", "COMMENT_BLOCK", "BUDGET", "QA_ROW", "TEST_PATH", "NOT_CODE", "MAX_REWORKS", "SIZE_LINE", "SIZE_ANY"}
    in_stages = tree("stages.py").body
    assert names <= {n.name for n in in_stages if isinstance(n, ast.FunctionDef)}
    assert top <= {t.id for n in in_stages if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    for n in tree("autopilot.py").body:  # 移した名前を autopilot.py の中で定義し直さない
        defined = {n.name} if isinstance(n, ast.FunctionDef) else {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
        assert not defined & (names | top), defined


def test_diff_size_calls_a_top_level_grep_instead_of_a_nested_function():
    t = tree("autopilot.py")
    diff_size = next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == "diff_size")
    assert not [n for n in ast.walk(diff_size) if isinstance(n, ast.FunctionDef) and n is not diff_size]
    assert any(isinstance(n, ast.FunctionDef) and n.name == "grep" for n in t.body)


def test_impact_and_main_only_call_top_level_functions_instead_of_nested_ones():
    t = tree("autopilot.py")
    for name in ("impact", "main_only"):
        fn = next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == name)
        assert not [n for n in ast.walk(fn) if isinstance(n, ast.FunctionDef) and n is not fn], name


def test_autopilot_main_names_every_cmd_function_instead_of_looking_them_up_through_globals():
    t = tree("autopilot.py")
    main = next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    named = {n.id for n in ast.walk(main) if isinstance(n, ast.Name)}
    cmds = {n.name for n in t.body if isinstance(n, ast.FunctionDef) and n.name.startswith("cmd_")}
    assert cmds <= named, sorted(cmds - named)
    assert "globals" not in named


def test_runlog_does_not_import_autopilot_even_inside_functions():
    t = tree("runlog.py")
    assert "autopilot" not in imported(t)
    assert not {"importlib", "<dynamic>"} & imported(t)
    assert imported(t) & MODULES <= {"stages"}


def test_runlog_has_no_autopilot_reference_or_sys_modules():
    for n in ast.walk(tree("runlog.py")):
        assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"runlog.py:{n.lineno}"
        assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"runlog.py:{n.lineno}"


def test_import_cycle_is_empty_in_scripts():
    assert in_cycle() == set()


def test_stages_repo_root_and_git_lines_call_git_through_one_function():
    funcs = {n.name: n for n in tree("stages.py").body if isinstance(n, ast.FunctionDef)}

    def calls(f, attr=None):
        return [n for n in ast.walk(f) if isinstance(n, ast.Call) and (
            attr is None and isinstance(n.func, ast.Name) or attr and isinstance(n.func, ast.Attribute) and n.func.attr == attr)]

    assert calls(funcs["run_git"], "run")
    for name in ("repo_root", "git_lines"):
        assert not calls(funcs[name], "run"), name
        assert "run_git" in {c.func.id for c in calls(funcs[name])}, name


def test_session_id_is_defined_only_in_stages_and_the_other_scripts_import_it():
    defined = [m for m in sorted(MODULES) if any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SESSION_ID" for t in n.targets) for n in ast.walk(tree(f"{m}.py")))]
    assert defined == ["stages"]


def module_passes():
    """autopilot.py の `sys.modules[__name__]` の出る場所の数と、それを引数に渡している `__import__("x")` の x。"""
    t = tree("autopilot.py")
    refs = [n for n in ast.walk(t) if isinstance(n, ast.Subscript) and "modules" in ast.dump(n.value) and "__name__" in ast.dump(n.slice)]
    passed = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Call):
            inner = n.func.value
            if isinstance(inner.func, ast.Name) and inner.func.id == "__import__" and any("modules" in ast.dump(a) for a in n.args):
                passed.add(inner.args[0].value)
    return len(refs), passed


def test_evidence_and_size_note_are_folded_into_autopilot():
    assert not {"evidence", "size_note"} & MODULES
    assert not {"evidence", "size_note"} & imported(tree("autopilot.py"))
    assert not (SCRIPTS / "evidence.py").exists() and not (SCRIPTS / "size_note.py").exists()
    names = {n.name for n in tree("autopilot.py").body if isinstance(n, ast.FunctionDef)}
    assert {"evidence_items", "size_notes"} <= names


def test_autopilot_imports_twenty_two_scripts_modules():
    assert len(imported(tree("autopilot.py")) & MODULES) == 22


def test_run_records_imports_only_stages_and_never_autopilot():
    assert imported(tree("run_records.py")) & MODULES == {"stages"}


def test_outside_imports_only_building_and_never_autopilot():
    assert imported(tree("outside.py")) & MODULES == {"building"}


def test_autopilot_passes_no_sys_modules_to_premises_or_rootcause():
    count, passed = module_passes()
    assert count == 0
    assert passed == set()


def test_autopilot_has_no_sys_modules_subscript_and_no_import_by_a_variable_name():
    t = tree("autopilot.py")
    assert not [n.lineno for n in ast.walk(t) if isinstance(n, ast.Subscript) and "modules" in ast.dump(n.value) and "__name__" in ast.dump(n.slice)]
    assert not [n.lineno for n in ast.walk(t) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "__import__"
                and not (n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str))]
    assert "goal" in imported(t) and "<dynamic>" not in imported(t)


ENTRY_MODULES = {"lineup", "overnight", "autopilot", "light", "goal"}


def test_premises_rootcause_consent_import_no_entry_module_and_take_no_module_argument():
    for name in ("premises", "rootcause", "consent"):
        t = tree(f"{name}.py")
        assert not (ENTRY_MODULES | {"importlib", "<dynamic>"}) & imported(t), name
        for n in ast.walk(t):
            assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"{name}.py:{n.lineno}"
            assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"{name}.py:{n.lineno}"
    args = lambda mod, fn: [a.arg for f in tree(f"{mod}.py").body if isinstance(f, ast.FunctionDef) and f.name == fn for a in f.args.args]
    assert args("premises", "check") == ["root", "start", "text", "commit"]
    assert args("rootcause", "consent") == ["d", "text", "warnings"]
    assert {"stages", "consent"} <= imported(tree("rootcause.py")) and "stages" in imported(tree("premises.py"))


def test_premise_grammar_and_at_start_live_in_premises_and_adr_error_in_consent_and_are_not_redefined_in_autopilot():
    moved = {"premises": {"RANGE", "PREMISE_ROWS", "HOW_ROWS", "PREMISE_KINDS", "HOW_PATH", "at_start"}, "consent": {"adr_error"}}
    for name, names in moved.items():
        assert names <= defined_in(name), name
    imports = {a.name for n in tree("autopilot.py").body if isinstance(n, ast.ImportFrom) and n.module in moved for a in n.names}
    assert {"RANGE", "at_start", "adr_error"} <= imports
    gone = set().union(*moved.values()) | {"_RANGE", "_HOW_ITEM", "_HOW_LIST", "_NONE"}
    assert not gone & defined_in("autopilot")
    assert "adr_error" not in {n.attr for n in ast.walk(tree("light.py")) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "ap"}


LOWER = {"state": {"load_state", "save_state"}, "out": {"report", "refuse", "AFTER_DONE"}, "session": {"session_file", "recorded_specs", "release"}}


def test_goal_does_not_import_or_name_autopilot_even_inside_functions():
    t = tree("goal.py")
    assert "autopilot" not in imported(t)
    assert not {"importlib", "<dynamic>"} & imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"goal.py:{n.lineno}"
        assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"goal.py:{n.lineno}"


def test_goal_is_outside_the_import_cycle():
    assert "goal" not in in_cycle()


def test_state_out_session_import_only_stages_among_scripts():
    for name in LOWER:
        t = tree(f"{name}.py")
        assert imported(t) & MODULES <= {"stages"}, name
        assert not {"autopilot", "importlib", "<dynamic>"} & imported(t), name


def test_moved_names_are_defined_in_state_out_session_and_not_redefined_in_autopilot():
    for name, names in LOWER.items():
        defined = {n.name for n in tree(f"{name}.py").body if isinstance(n, ast.FunctionDef)} | {t.id for n in tree(f"{name}.py").body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
        assert names <= defined, name
        imports = {a.name for n in tree("autopilot.py").body if isinstance(n, ast.ImportFrom) and n.module == name for a in n.names}
        assert names <= imports, name
    all_names = set().union(*LOWER.values())
    for n in tree("autopilot.py").body:
        defined = {n.name} if isinstance(n, ast.FunctionDef) else {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
        assert not defined & all_names, defined


def test_light_is_outside_the_import_cycle():
    assert "light" not in in_cycle()
    assert "light_rules" not in in_cycle()


def test_autopilot_does_not_import_light_even_inside_functions_or_by_name():
    t = tree("autopilot.py")
    assert not {"light", "importlib"} & imported(t)
    dynamic = [n for n in ast.walk(t) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "__import__"
               and not (n.args and isinstance(n.args[0], ast.Constant))]
    assert [ast.unparse(n) for n in dynamic] == []
    for n in ast.walk(t):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            assert n.value != "light", f"autopilot.py:{n.lineno}"


def test_light_rules_imports_only_stages_and_deploy_among_scripts():
    t = tree("light_rules.py")
    assert imported(t) & MODULES == {"stages", "deploy"}
    assert not {"autopilot", "importlib", "<dynamic>"} & imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"light_rules.py:{n.lineno}"
        assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"light_rules.py:{n.lineno}"


def test_light_rules_defines_the_moved_judgements_and_light_imports_them():
    names = {"DEFAULT_PROTECTED", "CONFIG", "EMPTY_TREE", "config_lines", "git", "patterns", "pathspecs", "changed", "hits", "KEYS", "command_errors", "errors"}
    defined = {n.name for n in tree("light_rules.py").body if isinstance(n, ast.FunctionDef)} | {
        t.id for n in tree("light_rules.py").body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert names <= defined
    light = tree("light.py")
    assert {"EMPTY_TREE", "command_errors", "hits"} <= {a.name for n in light.body if isinstance(n, ast.ImportFrom) and n.module == "light_rules" for a in n.names}
    for n in light.body:  # 移した名前を light.py の中で定義し直さない
        got = {n.name} if isinstance(n, ast.FunctionDef) else {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
        assert not got & names, got


def test_autopilot_check_calls_light_rules_errors():
    assert "light_rules" in imported(tree("autopilot.py"))


UPPER = {"lineup", "overnight", "autopilot", "light"}


def defined_in(name):
    body = tree(f"{name}.py").body
    return {n.name for n in body if isinstance(n, ast.FunctionDef)} | {t.id for n in body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}


def test_autopilot_does_not_import_or_name_lineup_even_inside_functions_or_by_name():
    t = tree("autopilot.py")
    assert not {"lineup", "importlib"} & imported(t)
    assert [ast.unparse(n) for n in ast.walk(t) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "__import__"
            and not (n.args and isinstance(n.args[0], ast.Constant))] == []
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Name) and n.id == "lineup"), f"autopilot.py:{n.lineno}"
        assert not (isinstance(n, ast.Constant) and n.value == "lineup"), f"autopilot.py:{n.lineno}"
    assert module_passes() == (0, set())


def test_autopilot_has_no_import_edge_to_lineup_and_there_is_no_cycle():
    graph = {m: imported(tree(f"{m}.py")) & MODULES - {m} for m in MODULES}
    assert "lineup" not in graph["autopilot"]
    assert in_cycle() == set()


def test_after_and_building_import_no_upper_module_even_inside_functions():
    for name in ("after", "building"):
        t = tree(f"{name}.py")
        assert not (UPPER | {"importlib", "<dynamic>"}) & imported(t), name
        for n in ast.walk(t):
            assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"{name}.py:{n.lineno}"
            assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"{name}.py:{n.lineno}"
    assert imported(tree("after.py")) & MODULES == {"stages"}
    assert imported(tree("building.py")) & MODULES == {"stages", "consent", "deploy", "carry"}


def test_after_and_building_define_the_moved_names_and_lineup_and_autopilot_import_them():
    moved = {"after": {"after_name", "AFTER", "NEXT", "pairs_file", "pairs"}, "building": {"head_and_body", "sha", "begin"}}
    for name, names in moved.items():
        assert names <= defined_in(name), name
    assert {"queue_lint", "enqueue", "queue_minutes", "session_of", "remember"} <= defined_in("autopilot")
    lineup_imports = {(n.module, a.name) for n in tree("lineup.py").body if isinstance(n, ast.ImportFrom) for a in n.names}
    assert {("after", "pairs"), ("after", "after_name"), ("after", "NEXT"), ("building", "begin")} <= lineup_imports
    autopilot_imports = {(n.module, a.name) for n in tree("autopilot.py").body if isinstance(n, ast.ImportFrom) for a in n.names}
    assert {("building", "head_and_body"), ("building", "sha"), ("building", "begin"), ("after", "after_name"), ("after", "NEXT")} <= autopilot_imports
    gone = {"after_name", "AFTER", "NEXT", "pairs_file", "pairs", "begin", "queue_lint", "enqueue", "minutes", "session_of", "remember"}
    assert not gone & defined_in("lineup")
    assert not {"head_and_body", "sha"} & defined_in("autopilot")


REVIEW_MOVED = {"INPUT_HEAD", "INPUT_NONE", "input_kinds", "input_fail_errors", "review_errors", "sha_errors", "dirty_code", "closed_handoff", "review_gate"}


def test_lineup_is_outside_the_import_cycle():
    assert "lineup" not in in_cycle()
    assert "review_rules" not in in_cycle()


def test_overnight_does_not_import_or_name_lineup_even_inside_functions_or_by_name():
    t = tree("overnight.py")
    assert not {"lineup", "importlib"} & imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Constant) and n.value == "lineup"), f"overnight.py:{n.lineno}"
        assert not (isinstance(n, ast.Name) and n.id == "lineup"), f"overnight.py:{n.lineno}"
    assert "after" in imported(t)


def test_autopilot_and_agent_gate_call_review_errors_and_review_gate_from_review_rules_not_overnight():
    hook = Path(__file__).resolve().parents[1] / "hooks" / "agent_gate.py"
    for text in ((SCRIPTS / "autopilot.py").read_text(encoding="utf-8"), hook.read_text(encoding="utf-8")):
        assert "overnight.review" not in text
    assert "review_rules" in imported(tree("autopilot.py"))
    assert "review_rules" in imported(ast.parse(hook.read_text(encoding="utf-8")))
    assert "overnight" in imported(ast.parse(hook.read_text(encoding="utf-8")))  # prototype_ok・ladder のために残す


def test_review_rules_imports_only_stages_and_deploy_among_scripts():
    t = tree("review_rules.py")
    assert imported(t) & MODULES <= {"stages", "deploy"}
    assert not (UPPER | {"importlib", "<dynamic>"}) & imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"review_rules.py:{n.lineno}"
        assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"review_rules.py:{n.lineno}"


def test_review_rules_defines_the_moved_judgements_and_overnight_does_not_redefine_them():
    assert REVIEW_MOVED <= defined_in("review_rules")
    assert not REVIEW_MOVED & defined_in("overnight")
    assert {"input_kinds", "dirty_code"} <= {a.name for n in tree("overnight.py").body if isinstance(n, ast.ImportFrom) and n.module == "review_rules" for a in n.names}


def test_spec_files_and_task_are_defined_in_stages_and_autopilot_and_overnight_use_them_from_there():
    assert {"SPEC_FILES", "TASK"} <= defined_in("stages")
    assert not {"SPEC_FILES", "TASK"} & defined_in("autopilot")
    assert {"SPEC_FILES", "TASK"} <= {a.name for n in tree("autopilot.py").body if isinstance(n, ast.ImportFrom) and n.module == "stages" for a in n.names}
    for n in ast.walk(tree("overnight.py")):
        assert not (isinstance(n, ast.Attribute) and n.attr in ("SPEC_FILES", "TASK") and isinstance(n.value, ast.Name) and n.value.id == "autopilot"), f"overnight.py:{n.lineno}"


MORNING_MOVED = {"report", "task_rows", "notify"}


def test_autopilot_does_not_import_overnight_even_inside_functions_or_by_name():
    t = tree("autopilot.py")
    assert "overnight" not in imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Constant) and n.value == "overnight"), f"autopilot.py:{n.lineno}"
    assert "morning" in imported(t)
    calls = {(n.func.value.id, n.func.attr) for n in ast.walk(t) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)}
    assert {("morning", "report"), ("morning", "notify")} <= calls


def test_morning_imports_only_lower_modules_among_scripts():
    t = tree("morning.py")
    assert imported(t) & MODULES <= {"deploy", "ladder", "transcript", "stages", "state"}
    assert not (UPPER | {"importlib", "<dynamic>"}) & imported(t)
    for n in ast.walk(t):
        assert not (isinstance(n, ast.Name) and n.id in ("autopilot", "ap")), f"morning.py:{n.lineno}"
        assert not (isinstance(n, ast.Attribute) and n.attr == "modules" and isinstance(n.value, ast.Name) and n.value.id == "sys"), f"morning.py:{n.lineno}"


def test_morning_defines_report_task_rows_and_notify_and_overnight_imports_them_without_redefining():
    assert MORNING_MOVED <= defined_in("morning")
    assert not MORNING_MOVED & defined_in("overnight")
    assert not MORNING_MOVED & defined_in("autopilot")
    assert MORNING_MOVED <= {a.name for n in tree("overnight.py").body if isinstance(n, ast.ImportFrom) and n.module == "morning" for a in n.names}
    assert "transcript" not in imported(tree("overnight.py"))


def test_morning_functions_stay_within_the_complexity_target_except_the_moved_notify():
    def ccn(f):
        return 1 + sum(isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension, ast.Assert)) for n in ast.walk(f)) \
            + sum(len(n.values) - 1 for n in ast.walk(f) if isinstance(n, ast.BoolOp))
    over = {n.name for n in tree("morning.py").body if isinstance(n, ast.FunctionDef) and ccn(n) > 10}
    assert over <= {"notify"}


ENTRIES = ("light.py", "lineup.py", "overnight.py")
OWNERS = {"state": {"load_state", "save_state"}, "out": {"refuse", "report"}, "session": {"release", "recorded_specs"}, "building": {"sha"},
          "stages": {"stated_size", "COMMENT_BLOCK", "section", "repo_root", "git_lines", "SESSION_ID", "requirements"}}


def owner_uses(root):
    """`<持ち主のモジュール>.<名前>` で使っている持ち主のモジュールの名前（局所変数 out の `out.stdout` などは数えない）。"""
    return {n.value.id for n in ast.walk(root) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.attr in OWNERS.get(n.value.id, ())}


def autopilot_attrs(name):
    """入口のモジュールが `ap.<名前>`・`autopilot.<名前>` で使う名前と行。"""
    return [(n.attr, n.lineno) for n in ast.walk(tree(name)) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ("ap", "autopilot")]


def autopilot_defined():
    body = tree("autopilot.py").body
    return {n.name for n in body if isinstance(n, (ast.FunctionDef, ast.ClassDef))} | {t.id for n in body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}


def autopilot_imported():
    return {a.asname or a.name for n in tree("autopilot.py").body if isinstance(n, ast.ImportFrom) and n.module in MODULES for a in n.names}


def test_entries_use_only_names_defined_in_autopilot_and_none_re_exported_from_lower_modules():
    defined, reexported = autopilot_defined(), autopilot_imported() - autopilot_defined()
    for name in ENTRIES:
        for attr, line in autopilot_attrs(name):
            assert attr in defined, f"{name}:{line} {attr}"
            assert attr not in reexported, f"{name}:{line} {attr}"


def test_entries_use_the_owner_module_only_where_the_module_name_is_not_rebound():
    for name in ENTRIES:
        for f in ast.walk(tree(name)):
            if not isinstance(f, ast.FunctionDef):
                continue
            bound = {a.arg for a in f.args.args + f.args.kwonlyargs} | {n.id for n in ast.walk(f) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            used = owner_uses(f)
            assert not used & bound, f"{name}:{f.name} {used & bound}"


def test_entries_import_the_owner_modules_they_use_and_the_owners_do_not_import_the_entries():
    for name in ENTRIES:
        t = tree(name)
        used = owner_uses(t)
        top = {a.name for n in t.body if isinstance(n, ast.Import) for a in n.names}
        assert used <= top, f"{name} {used - top}"
    for owner in OWNERS:
        assert not {"light", "lineup", "overnight", "autopilot"} & imported(tree(f"{owner}.py")), owner
    assert not {"light", "lineup", "overnight"} & in_cycle()


def test_watch_uses_no_name_autopilot_imported_from_the_lower_modules_and_imports_them_from_their_owners():
    reexported = autopilot_imported() - autopilot_defined()
    for attr, line in autopilot_attrs("watch.py"):
        assert attr not in reexported, f"watch.py:{line} {attr}"
    owned = {(n.module, a.name) for n in tree("watch.py").body if isinstance(n, ast.ImportFrom) for a in n.names}
    assert {("session", "recorded_specs"), ("session", "session_file"), ("state", "load_state"), ("stages", "repo_root")} <= owned


def test_no_script_uses_a_name_autopilot_imported_from_the_lower_modules():
    reexported = autopilot_imported() - autopilot_defined()
    for name in sorted(MODULES):
        for attr, line in autopilot_attrs(f"{name}.py"):
            assert attr not in reexported, f"{name}.py:{line} {attr}"


def test_every_name_autopilot_imports_from_scripts_modules_is_used_in_autopilot():
    t = tree("autopilot.py")
    used = {n.id for n in ast.walk(t) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    assert sorted(autopilot_imported() - used) == []


def test_state_approver_marks_match_the_advisor_prefix_and_the_light_flow_sentence():
    import sys
    sys.path.insert(0, str(SCRIPTS))
    import advisor_approval
    import state
    assert advisor_approval.BY_PREFIX.startswith(state.ADVISOR_MARK)
    assert f"{state.LIGHT_MARK}: " in (SCRIPTS / "light.py").read_text(encoding="utf-8")
