"""Huấn luyện Faster R-CNN MobileNetV3-Large FPN (torchvision) trên VNTS — detector hai giai đoạn.

Được gọi từ `ml.train` (family: torchvision). Không lật ngang ảnh (biển có tính hướng).
Chọn checkpoint tốt nhất theo mAP@0.5:0.95 (pycocotools) trên validation.
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
import yaml
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import ColorJitter
from torchvision.transforms.functional import pil_to_tensor

from ml.common import ROOT
from vntsr.engines.frcnn import build_frcnn


class YoloDetDataset(Dataset):
    """Đọc bố cục YOLO (images/<split>, labels/<split>) và trả target kiểu torchvision."""

    def __init__(self, root: Path, split: str, train: bool, fraction: float = 1.0, seed: int = 42):
        self.imgs = sorted((root / "images" / split).glob("*.jpg"))
        if fraction < 1.0:
            random.Random(seed).shuffle(self.imgs)
            self.imgs = sorted(self.imgs[: max(8, int(len(self.imgs) * fraction))])
        self.lbl_dir = root / "labels" / split
        self.train = train
        self.jitter = ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.02)

    def __len__(self) -> int:
        return len(self.imgs)

    def __getitem__(self, i: int):
        p = self.imgs[i]
        img = Image.open(p).convert("RGB")
        W, H = img.size
        rows = [r.split() for r in (self.lbl_dir / f"{p.stem}.txt").read_text().splitlines() if r.strip()]
        boxes = [[(float(x) - float(w) / 2) * W, (float(y) - float(h) / 2) * H, (float(x) + float(w) / 2) * W,
                  (float(y) + float(h) / 2) * H] for _, x, y, w, h in rows]
        labels = [int(r[0]) + 1 for r in rows]          # 0 dành cho nền
        if self.train:
            img = self.jitter(img)
        target = {"boxes": torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                  "labels": torch.tensor(labels, dtype=torch.int64), "image_id": int(p.stem)}
        return pil_to_tensor(img).float().div(255), target


def collate(batch):
    return tuple(zip(*batch, strict=True))


@torch.inference_mode()
def coco_map(model, loader, ann_file: Path, device) -> tuple[float, float]:
    """mAP@0.5:0.95 và mAP@0.5 bằng pycocotools trên loader (dùng cho validation)."""
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    model.eval()
    dets, img_ids = [], []
    for imgs, targets in loader:
        img_ids += [t["image_id"] for t in targets]
        outs = model([im.to(device) for im in imgs])
        for o, t in zip(outs, targets, strict=True):
            b = o["boxes"].cpu().numpy()
            for bb, s, l in zip(b, o["scores"].cpu().numpy(), o["labels"].cpu().numpy(), strict=True):
                dets.append({"image_id": t["image_id"], "category_id": int(l) - 1,
                             "bbox": [float(bb[0]), float(bb[1]), float(bb[2] - bb[0]), float(bb[3] - bb[1])], "score": float(s)})
    if not dets:
        return 0.0, 0.0
    with contextlib.redirect_stdout(io.StringIO()):
        gt = COCO(str(ann_file))
        ev = COCOeval(gt, gt.loadRes(dets), "bbox")
        ev.params.imgIds = sorted(img_ids)
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
    return float(ev.stats[0]), float(ev.stats[1])


def train_frcnn(exp: dict, smoke: bool, run_name: str) -> dict:
    seed = exp["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    ta = exp["train_args"]
    data_cfg = yaml.safe_load((ROOT / exp["data"]).read_text(encoding="utf-8"))
    root, n_cls = Path(data_cfg["path"]), len(data_cfg["names"])
    device = torch.device(f"cuda:{exp['device']}" if torch.cuda.is_available() else "cpu")
    run_dir = ROOT / exp["out_dir"] / run_name
    (run_dir / "weights").mkdir(parents=True, exist_ok=True)

    frac = 0.1 if smoke else 1.0
    epochs = 1 if smoke else exp["epochs"]
    tr = DataLoader(YoloDetDataset(root, "train", True, frac, seed), batch_size=exp["batch"], shuffle=True,
                    num_workers=exp["workers"], collate_fn=collate, drop_last=True, persistent_workers=exp["workers"] > 0)
    va = DataLoader(YoloDetDataset(root, "val", False, frac, seed), batch_size=exp["batch"], shuffle=False,
                    num_workers=exp["workers"], collate_fn=collate, persistent_workers=exp["workers"] > 0)

    min_size, max_size = ta["min_size"], ta["max_size"]
    # Huấn luyện đa tỉ lệ quanh min_size; suy luận ở đúng min_size.
    train_sizes = tuple(sorted({int(min_size * s) // 32 * 32 for s in (0.8, 0.9, 1.0, 1.1, 1.2)}))
    model = build_frcnn(n_cls, train_sizes, max_size, pretrained=True).to(device)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.SGD(params, lr=ta["lr"], momentum=ta["momentum"], weight_decay=ta["weight_decay"])
    total_it, warm = epochs * len(tr), min(500, len(tr))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda it: (it + 1) / warm if it < warm else 0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * (it - warm) / max(1, total_it - warm))))
    scaler = torch.amp.GradScaler("cuda", enabled=exp["amp"] and device.type == "cuda")

    fields = ["epoch", "time", "train/loss", "train/loss_classifier", "train/loss_box_reg", "train/loss_objectness",
              "train/loss_rpn_box_reg", "metrics/mAP50(B)", "metrics/mAP50-95(B)", "lr/pg0"]
    rows, best, best_ep, t0 = [], -1.0, 0, time.time()
    for ep in range(1, epochs + 1):
        model.train()
        model.transform.min_size = train_sizes
        agg, n = {}, 0
        for imgs, targets in tr:
            imgs = [im.to(device, non_blocking=True) for im in imgs]
            tg = [{"boxes": t["boxes"].to(device), "labels": t["labels"].to(device)} for t in targets]
            with torch.autocast("cuda", enabled=scaler.is_enabled()):
                losses = model(imgs, tg)
                loss = sum(losses.values())
            if not torch.isfinite(loss):
                raise RuntimeError(f"Loss không hữu hạn ở epoch {ep}: {losses}")
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            for k, v in {"loss": loss, **losses}.items():
                agg[k] = agg.get(k, 0.0) + float(v)
            n += 1
        model.transform.min_size = (min_size,)
        m5095, m50 = coco_map(model, va, root / "annotations_val.json", device)
        row = {"epoch": ep, "time": round(time.time() - t0, 1), "train/loss": agg["loss"] / n,
               "train/loss_classifier": agg["loss_classifier"] / n, "train/loss_box_reg": agg["loss_box_reg"] / n,
               "train/loss_objectness": agg["loss_objectness"] / n, "train/loss_rpn_box_reg": agg["loss_rpn_box_reg"] / n,
               "metrics/mAP50(B)": m50, "metrics/mAP50-95(B)": m5095, "lr/pg0": opt.param_groups[0]["lr"]}
        rows.append(row)
        with open(run_dir / "results.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        ckpt = {"arch": "fasterrcnn_mobilenet_v3_large_fpn", "num_classes": n_cls, "min_size": min_size,
                "max_size": max_size, "epoch": ep, "state_dict": model.state_dict()}
        torch.save(ckpt, run_dir / "weights" / "last.pth")
        if m5095 > best:
            best, best_ep = m5095, ep
            torch.save(ckpt, run_dir / "weights" / "best.pth")
        print(f"epoch {ep}/{epochs} loss={row['train/loss']:.4f} val mAP50={m50:.4f} mAP50-95={m5095:.4f} "
              f"({(time.time() - t0) / 60:.1f} min)", flush=True)
        if ep - best_ep >= exp["patience"]:
            print(f"early stopping tại epoch {ep} (không cải thiện sau {exp['patience']} epoch)")
            break
    b = max(rows, key=lambda r: r["metrics/mAP50-95(B)"])
    (run_dir / "args.json").write_text(json.dumps(exp, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return {"run_dir": run_dir, "best": run_dir / "weights" / "best.pth", "epochs_ran": len(rows), "best_epoch": b["epoch"],
            "val_precision": None, "val_recall": None, "val_map50": b["metrics/mAP50(B)"], "val_map50_95": b["metrics/mAP50-95(B)"]}
