"""#421 のテストが agent の記録の写しを置くための関数。"""
import json
import os
import time

from test_autopilot import iso

OWN = "sess"  # transcript(tmp_path, ...) の既定の session id
RUNNING = json.dumps({"requestShape": "background"})
FINISHED = json.dumps({"requestShape": "background", "finished": True})
SMALL, BIG = "{}\n", "{}\n" * 5


def row_text(ago):
    return json.dumps({"type": "assistant", "timestamp": iso(ago), "message": {"role": "assistant", "content": []}}) + "\n"


def put(path, side, name, body, ago):
    f = path.parent / side / "subagents" / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")
    t = time.time() - ago
    os.utime(f, (t, t))


def copy(path, side, body, ago, meta=RUNNING, meta_ago=0, agent="a1"):
    """side のディレクトリに agent の jsonl（body が None なら置かない）と meta.json（meta が None なら置かない）の写しを置く。"""
    if body is not None:
        put(path, side, f"agent-{agent}.jsonl", body, ago)
    if meta is not None:
        put(path, side, f"agent-{agent}.meta.json", meta, meta_ago)
