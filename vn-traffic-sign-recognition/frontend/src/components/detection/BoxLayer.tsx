/**
 * Lớp khung hộp phủ lên ảnh/video. Toạ độ hộp theo pixel của ảnh gốc (imageW × imageH),
 * vị trí đặt bằng phần trăm nên luôn đúng tỉ lệ khi vùng hiển thị co giãn.
 * Nhãn (mã biển + %) được xếp tránh đè lên hộp và nhãn khác theo kích thước hiển thị thực tế.
 */
import clsx from "clsx";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Box } from "@/lib/api/types";
import { fmtPct, readableOn } from "@/lib/format";
import { useGroupMeta } from "@/lib/hooks";

export interface OverlayBox {
  key: string | number;
  box: Box;
  group: string;
  code: string;
  name: string;
  score: number;
  trusted: boolean;
}

interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

const LABEL_H = 17;
const CHAR_W = 6.35;

function overlap(a: Rect, b: Rect): number {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}

/** Xếp nhãn: thử trên / dưới / phải / trái, chọn vị trí ít đè nhất lên các hộp và nhãn đã đặt. */
function placeLabels(boxes: OverlayBox[], imageW: number, W: number, H: number, text: (b: OverlayBox) => string): Map<string | number, Rect> {
  const s = W / imageW;
  const rects = boxes.map((b) => ({ x: b.box[0] * s, y: b.box[1] * s, w: (b.box[2] - b.box[0]) * s, h: (b.box[3] - b.box[1]) * s }));
  const placed: Rect[] = [];
  const out = new Map<string | number, Rect>();
  const order = boxes.map((_, i) => i).sort((a, b) => boxes[b]!.score - boxes[a]!.score);
  for (const i of order) {
    const b = boxes[i]!;
    const r = rects[i]!;
    const w = Math.ceil(text(b).length * CHAR_W + 10);
    const clampX = (x: number) => Math.max(0, Math.min(W - w, x));
    const cands: Rect[] = [
      { x: clampX(r.x - 1), y: r.y - LABEL_H - 2, w, h: LABEL_H },
      { x: clampX(r.x - 1), y: r.y + r.h + 2, w, h: LABEL_H },
      { x: r.x + r.w + 3, y: r.y - 1, w, h: LABEL_H },
      { x: r.x - w - 3, y: r.y - 1, w, h: LABEL_H },
      { x: clampX(r.x + r.w - w + 1), y: r.y - LABEL_H - 2, w, h: LABEL_H },
      { x: clampX(r.x + r.w - w + 1), y: r.y + r.h + 2, w, h: LABEL_H },
      { x: r.x + r.w + 3, y: r.y + r.h - LABEL_H + 1, w, h: LABEL_H },
      { x: r.x - w - 3, y: r.y + r.h - LABEL_H + 1, w, h: LABEL_H },
    ].filter((c) => c.x >= 0 && c.y >= 0 && c.x + c.w <= W + 0.5 && c.y + c.h <= H + 0.5);
    let best: Rect | null = null;
    let bestCost = Infinity;
    for (const c of cands) {
      let cost = 0;
      for (let j = 0; j < rects.length; j++) if (j !== i) cost += overlap(c, rects[j]!);
      for (const p of placed) cost += overlap(c, p) * 2;
      if (cost < bestCost) {
        bestCost = cost;
        best = c;
        if (cost === 0) break;
      }
    }
    const final = best ?? { x: clampX(r.x), y: Math.max(0, Math.min(H - LABEL_H, r.y)), w, h: LABEL_H };
    placed.push(final);
    out.set(b.key, final);
  }
  return out;
}

export function BoxLayer({
  imageW,
  imageH,
  boxes,
  activeKey,
  onActiveChange,
  interactive = true,
  showLabels = true,
}: {
  imageW: number;
  imageH: number;
  boxes: OverlayBox[];
  activeKey?: string | number | null;
  onActiveChange?: (key: string | number | null) => void;
  interactive?: boolean;
  showLabels?: boolean;
}) {
  const meta = useGroupMeta();
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<{ w: number; h: number }>({ w: 0, h: 0 });

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const r = entries[0]?.contentRect;
      if (r) setSize((prev) => (Math.abs(prev.w - r.width) < 0.5 && Math.abs(prev.h - r.height) < 0.5 ? prev : { w: r.width, h: r.height }));
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const labelText = (b: OverlayBox) => `${b.code} ${fmtPct(b.score)}`;
  const labels = useMemo(
    () => (showLabels && size.w > 0 && imageW > 0 ? placeLabels(boxes, imageW, size.w, size.h, labelText) : new Map<string | number, Rect>()),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [boxes, imageW, size.w, size.h, showLabels],
  );

  const hasActive = activeKey !== null && activeKey !== undefined && boxes.some((b) => b.key === activeKey);

  return (
    <div ref={ref} className="pointer-events-none absolute inset-0 overflow-hidden">
      {imageW > 0 &&
        imageH > 0 &&
        boxes.map((b) => {
          const color = meta.color(b.group);
          const active = b.key === activeKey;
          const [x1, y1, x2, y2] = b.box;
          const label = labels.get(b.key);
          const text = labelText(b);
          return (
            <div key={b.key} className={clsx("transition-opacity duration-150", hasActive && !active && "opacity-40")}>
              <div
                role={interactive ? "button" : undefined}
                tabIndex={interactive ? 0 : undefined}
                aria-label={interactive ? `${b.code} – ${b.name}, độ tin cậy ${fmtPct(b.score)}${b.trusted ? "" : ", cần kiểm tra"}` : undefined}
                onMouseEnter={interactive ? () => onActiveChange?.(b.key) : undefined}
                onMouseLeave={interactive ? () => onActiveChange?.(null) : undefined}
                onFocus={interactive ? () => onActiveChange?.(b.key) : undefined}
                onBlur={interactive ? () => onActiveChange?.(null) : undefined}
                className={clsx("absolute rounded-[3px]", interactive && "pointer-events-auto cursor-pointer", active ? "z-20" : "z-10")}
                style={{
                  left: `${(x1 / imageW) * 100}%`,
                  top: `${(y1 / imageH) * 100}%`,
                  width: `${((x2 - x1) / imageW) * 100}%`,
                  height: `${((y2 - y1) / imageH) * 100}%`,
                  border: `2px ${b.trusted ? "solid" : "dashed"} ${color}`,
                  boxShadow: active ? `0 0 0 2px #fff, 0 0 0 4px ${color}, 0 0 18px 2px ${color}` : "0 0 0 1px rgba(255,255,255,0.85)",
                  minWidth: 6,
                  minHeight: 6,
                }}
              />
              {label && (
                <span
                  aria-hidden="true"
                  className={clsx("num absolute whitespace-nowrap rounded-[4px] px-[5px] text-[10.5px] font-semibold leading-[17px]", active ? "z-30" : "z-[15]")}
                  style={{
                    left: label.x,
                    top: label.y,
                    height: LABEL_H,
                    background: color,
                    color: readableOn(color),
                    boxShadow: "0 0 0 1px rgba(255,255,255,0.9), 0 1px 3px rgba(13,16,20,0.35)",
                  }}
                >
                  {text}
                </span>
              )}
            </div>
          );
        })}
    </div>
  );
}
