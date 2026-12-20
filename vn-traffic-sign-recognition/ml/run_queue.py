"""Chạy tuần tự các thực nghiệm, mỗi thực nghiệm một tiến trình riêng (giải phóng VRAM giữa các run).

    python -m ml.run_queue                      # đọc danh sách từ artifacts/experiments/_queue/queue.txt
    python -m ml.run_queue --wait-pid 1234      # chờ một tiến trình huấn luyện đang chạy kết thúc rồi mới bắt đầu

`queue.txt`: mỗi dòng một id thực nghiệm (dòng bắt đầu bằng # bị bỏ qua). File được ĐỌC LẠI trước mỗi lần chọn
run kế tiếp nên có thể thêm / đổi thứ tự khi hàng đợi đang chạy. Run đã `done` được bỏ qua; run lỗi không chạy lại
trong cùng phiên. Log: artifacts/experiments/_queue/<exp>.log · trạng thái: status.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

from ml.common import ROOT, load_experiment, now, write_json

QDIR = ROOT / "artifacts" / "experiments" / "_queue"


def pid_alive(pid: int) -> bool:
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    return str(pid) in out


def is_done(exp_id: str) -> bool:
    exp = load_experiment(exp_id)
    meta = ROOT / exp["out_dir"] / exp_id / "run_meta.json"
    return meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("status") == "done"


def read_queue() -> list[str]:
    f = QDIR / "queue.txt"
    return [ln.strip() for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")] if f.exists() else []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-pid", type=int, default=0)
    a = ap.parse_args()
    QDIR.mkdir(parents=True, exist_ok=True)
    while a.wait_pid and pid_alive(a.wait_pid):
        time.sleep(15)
    status = {"started": now(), "runs": {}}
    failed: set[str] = set()
    while True:
        try:
            nxt = next((e for e in read_queue() if e not in failed and not is_done(e)), None)
        except KeyError as e:                       # id sai trong queue.txt
            print(f"QUEUE config error: {e}", flush=True)
            break
        if not nxt:
            break
        status["runs"][nxt] = {"state": "running", "started": now()}
        write_json(QDIR / "status.json", status)
        t0 = time.time()
        with open(QDIR / f"{nxt}.log", "w", encoding="utf-8") as log:
            rc = subprocess.call([sys.executable, "-X", "utf8", "-m", "ml.train", "--exp", nxt], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if rc != 0:
            failed.add(nxt)
        status["runs"][nxt].update(state="done" if rc == 0 else f"failed (rc={rc})", finished=now(), minutes=round((time.time() - t0) / 60, 1))
        write_json(QDIR / "status.json", status)
        print(f"QUEUE {nxt}: {status['runs'][nxt]['state']} in {status['runs'][nxt]['minutes']} min", flush=True)
    status["finished"] = now()
    write_json(QDIR / "status.json", status)
    print("QUEUE FINISHED", flush=True)


if __name__ == "__main__":
    main()
