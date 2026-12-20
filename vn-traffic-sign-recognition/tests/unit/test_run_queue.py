"""FR-003: hàng đợi chạy tuần tự, bỏ qua run đã `done`, một run lỗi không chặn các run sau (không huấn luyện thật)."""
from __future__ import annotations

import json
import sys

from ml import run_queue


def test_queue_skips_done_and_continues_after_failure(tmp_path, monkeypatch):
    (tmp_path / "queue.txt").write_text("# chú thích\nA\nB\n\nC\n", encoding="utf-8")
    launched: list[str] = []

    def fake_call(cmd, **kw):
        exp = cmd[cmd.index("--exp") + 1]
        launched.append(exp)
        return 1 if exp == "B" else 0

    monkeypatch.setattr(run_queue, "QDIR", tmp_path)
    monkeypatch.setattr(run_queue, "is_done", lambda e: e == "A" or (e == "C" and "C" in launched))
    monkeypatch.setattr(run_queue.subprocess, "call", fake_call)
    monkeypatch.setattr(sys, "argv", ["run_queue"])
    run_queue.main()

    assert launched == ["B", "C"]                                   # A đã done -> bỏ qua; B lỗi không chạy lại, C vẫn chạy
    runs = json.loads((tmp_path / "status.json").read_text(encoding="utf-8"))["runs"]
    assert runs["B"]["state"] == "failed (rc=1)" and runs["C"]["state"] == "done" and "A" not in runs
    assert (tmp_path / "B.log").exists() and (tmp_path / "C.log").exists()
