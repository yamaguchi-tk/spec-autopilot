"""小さい不具合の再現（Issue 195・202・206・216）。

範囲: autopilot.py の CLI が権限の誤りを 1 行で終えること、lineup.put_on の fetch に --no-prune を付けること、
      overnight.py の await が await.json を一時ファイルから置き換えて作り、書けない・置き換えられない OSError のときは
      一時ファイルを消して上げ直すこと（state.save_state の state.json も同じ。Issue 216）。判定（通す・止める）は変えない
想定する脅威: 事故（権限の誤り・git の設定・同時に読むプロセス）だけ
やらないこと: CLI の文としての、権限の誤り以外の OSError の扱い、put_on 以外の fetch、await.json を読む側の変更"""
import errno
import json
import os
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest

from test_autopilot import PLUGIN

sys.path.insert(0, str(PLUGIN / "scripts"))
import lineup  # noqa: E402
import overnight  # noqa: E402

CLI = PLUGIN / "scripts" / "autopilot.py"


@pytest.mark.skipif(os.geteuid() == 0, reason="root は権限の無いディレクトリも読める")
@pytest.mark.parametrize("args", [["status"], ["check"], ["done"], ["approve", "--by", "x"]])
def test_a_spec_dir_without_permissions_ends_with_one_line(tmp_path, args):
    """Issue 195: 読めない spec のディレクトリで、traceback ではなく権限の無いファイルを挙げた 1 行で終わる。"""
    r = subprocess.run([sys.executable, str(CLI), "init", "demo"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    [d] = [p for p in (tmp_path / "docs" / "specs").iterdir() if p.is_dir()]  # .gitignore は数えない
    d.chmod(0)
    try:
        r = subprocess.run([sys.executable, str(CLI), args[0], str(d), *args[1:]], cwd=tmp_path, capture_output=True, text=True)
    finally:
        d.chmod(0o755)
    assert r.returncode != 0 and r.stdout == "" and len(r.stderr.splitlines()) == 1
    assert "Traceback" not in r.stderr
    assert "権限が無い" in r.stderr and d.name in r.stderr


def test_put_on_keeps_remote_refs_when_the_config_prunes(tmp_path):
    """Issue 202: put_on の fetch は、設定の prune で remote の消えたブランチの ref を消さない。"""
    def git(cwd, *a):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()
    origin, clone = tmp_path / "origin", tmp_path / "clone"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    git(origin, "commit", "-q", "--allow-empty", "-m", "c0")
    git(origin, "branch", "child")
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(origin, "branch", "-D", "child")
    git(clone, "config", "fetch.prune", "true")
    lineup.put_on(clone, "0" * 40)  # 手元に無い base なので fetch を回す
    assert git(clone, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/child") == "refs/remotes/origin/child"


def test_await_writes_its_record_by_replacing_a_finished_file(tmp_path, monkeypatch):
    """Issue 206: await.json は書き終えた一時ファイルからの置き換えで作る（読む側が書きかけを読まない）。"""
    d = tmp_path / "spec"
    d.mkdir()
    replaced = []
    real = os.replace
    monkeypatch.setattr(overnight.state, "load_state", lambda _d: {"phase": "building"})
    monkeypatch.setattr(overnight, "await_target", lambda *_: ("abc", [], None, None))
    monkeypatch.setattr(overnight, "await_result", lambda *_: (
        "success", [json.loads((d / "await.json").read_text(encoding="utf-8"))["kind"]], {}))
    monkeypatch.setattr(overnight.os, "replace", lambda src, dst: (replaced.append(os.fspath(dst)), real(src, dst)))
    a = Namespace(dir=str(d), kind="ci", pr=7, timeout_min=1)
    assert overnight.cmd_await(a) == 0
    assert replaced == [str(d / "await.json")]
    assert not (d / "await.json").exists() and [p.name for p in d.iterdir()] == ["awaits.jsonl"]


@pytest.mark.parametrize("where", ["write", "replace"])
def test_await_leaves_no_temporary_file_when_writing_fails(tmp_path, monkeypatch, where):
    """書き込みの途中か置き換えで OSError になっても、一時ファイルを spec のディレクトリに残さない（spec のディレクトリは commit する）。"""
    d = tmp_path / "spec"
    d.mkdir()
    monkeypatch.setattr(overnight.state, "load_state", lambda _d: {"phase": "building"})
    monkeypatch.setattr(overnight, "await_target", lambda *_: ("abc", [], None, None))
    if where == "write":
        real = Path.write_text

        def partial(self, text, *a, **k):  # 一時ファイルを途中まで書いてから落ちる
            real(self, text[:5], *a, **k)
            raise OSError(errno.ENOSPC, "No space left on device", str(self))
        monkeypatch.setattr(Path, "write_text", partial)
    else:
        def fail(src, dst):
            raise OSError(errno.ENOSPC, "No space left on device", str(dst))
        monkeypatch.setattr(overnight.os, "replace", fail)
    with pytest.raises(OSError) as e:
        overnight.cmd_await(Namespace(dir=str(d), kind="ci", pr=7, timeout_min=1))
    assert e.value.errno == errno.ENOSPC
    assert list(d.iterdir()) == []


@pytest.mark.parametrize("err, shown", [(PermissionError(13, "Permission denied", "/x/state.json"), "/x/state.json に権限が無い（Permission denied）"),
                                        (PermissionError("x"), "PermissionError に権限が無い（x）")])
def test_cli_permission_error_line(monkeypatch, err, shown):
    """ファイル名や OS の文を持たない PermissionError でも、元の文を落とさずに 1 行で終える。"""
    import autopilot

    def boom(a):
        raise err
    monkeypatch.setattr(autopilot, "cmd_status", boom)
    with pytest.raises(SystemExit) as e:
        autopilot.main(["status", "x"])
    assert e.value.code == f"ERROR: {shown}"


@pytest.mark.parametrize("where", ["write", "replace"])
def test_save_state_leaves_no_temporary_file_when_writing_fails(tmp_path, monkeypatch, where):
    """Issue 216: state.save_state も、書き込みの途中か置き換えで OSError になったら一時ファイルを消してから上げ直す（ladder.py・await と同じ形）。"""
    import state
    d = tmp_path / "spec"
    d.mkdir()
    if where == "write":
        real = Path.write_text

        def partial(self, text, *a, **k):  # 一時ファイルを途中まで書いてから落ちる
            real(self, text[:5], *a, **k)
            raise OSError(errno.ENOSPC, "No space left on device", str(self))
        monkeypatch.setattr(Path, "write_text", partial)
    else:
        def fail(src, dst):
            raise OSError(errno.ENOSPC, "No space left on device", str(dst))
        monkeypatch.setattr(state.os, "replace", fail)
    with pytest.raises(OSError) as e:
        state.save_state(d, {"phase": "building"})
    assert e.value.errno == errno.ENOSPC
    assert list(d.iterdir()) == []
