import { Star } from "lucide-react";
import type { EvalMetrics, Experiment, ExperimentSummary } from "@/lib/api/types";
import { shortId } from "@/lib/format";
import { Badge } from "@/components/ui";

export type Split = "val" | "test";
export const SPLIT_LABEL: Record<Split, string> = { val: "Validation", test: "Test" };

export function metricsOf(e: Experiment, split: Split): EvalMetrics | null {
  return (split === "val" ? e.val : e.test) ?? null;
}

/** Nhãn ngắn của thí nghiệm trên trục biểu đồ: "E04 · YOLO11n" (+ kích thước ảnh nếu khác 640). */
export function expLabel(e: Experiment): string {
  const size = e.imgsz && e.imgsz !== 640 ? ` · ${e.imgsz}` : "";
  return `${shortId(e.id)} · ${e.arch}${size}${e.comparable ? "" : " ※"}`;
}

export const METRIC_LABEL: Record<string, string> = {
  map50: "mAP@0.5",
  map50_95: "mAP@0.5:0.95",
  map75: "mAP@0.75",
  ap_small: "AP biển nhỏ",
  ap_medium: "AP biển vừa",
  ap_large: "AP biển lớn",
  precision: "Precision",
  recall: "Recall",
  f1: "F1",
};

export const REFERENCE_NOTE = "Tham chiếu – không so sánh công bằng";

/** Nhãn vai trò: baseline / khuyến nghị / tham chiếu. */
export function RoleBadges({ exp, recommended }: { exp: Experiment; recommended: string | null }) {
  return (
    <>
      {exp.role === "baseline" && <Badge tone="dark">Baseline</Badge>}
      {recommended === exp.id && (
        <Badge tone="green" icon={<Star className="h-3 w-3" aria-hidden="true" />}>
          Khuyến nghị
        </Badge>
      )}
      {!exp.comparable && (
        <Badge tone="violet" className="!whitespace-normal text-left" title="Model có sẵn của bên thứ ba, huấn luyện theo cách chia dữ liệu khác — số đo chỉ để tham khảo">
          {REFERENCE_NOTE}
        </Badge>
      )}
    </>
  );
}

export function hasAnyReference(s: ExperimentSummary): boolean {
  return s.experiments.some((e) => !e.comparable);
}

export function isNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}
