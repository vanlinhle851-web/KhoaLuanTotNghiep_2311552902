/** Hiển thị một lượt nhận diện: ảnh + khung hộp, danh sách biển (hover đồng bộ), phản hồi Đúng/Sai. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Check, CircleCheck, CircleDashed, Clock, Cpu, Gauge, ScanSearch, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { errorMessage } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { Box, DetectionItem, Feedback, ReviewStatus, Run } from "@/lib/api/types";
import { fmtInt, fmtMs, fmtNum, fmtPct } from "@/lib/format";
import { useGroupMeta } from "@/lib/hooks";
import { GroupBadge, SignPlate, SignThumb } from "@/components/signs";
import { useToast } from "@/components/Toast";
import { Badge, EmptyState, Spinner } from "@/components/ui";
import { BoxLayer, type OverlayBox } from "./BoxLayer";

export function toOverlay(items: Pick<DetectionItem, "class_code" | "name_vi" | "group" | "score" | "box" | "trusted">[], keyOf: (i: number) => string | number): OverlayBox[] {
  return items.map((it, i) => ({ key: keyOf(i), box: it.box, group: it.group, code: it.class_code, name: it.name_vi, score: it.score, trusted: it.trusted }));
}

/** Ảnh co giãn giữ đúng tỉ lệ + lớp hộp phủ lên. */
export function DetectionCanvas({
  src,
  alt,
  imageW,
  imageH,
  boxes,
  activeKey,
  onActiveChange,
  maxHeightVh = 68,
  className,
  children,
}: {
  src: string;
  alt: string;
  imageW: number;
  imageH: number;
  boxes: OverlayBox[];
  activeKey?: string | number | null;
  onActiveChange?: (key: string | number | null) => void;
  maxHeightVh?: number;
  className?: string;
  children?: ReactNode;
}) {
  const ratio = imageW > 0 && imageH > 0 ? imageW / imageH : 16 / 9;
  return (
    <div className={clsx("flex w-full justify-center rounded-lg bg-asphalt-950", className)}>
      <div className="relative w-full overflow-hidden rounded-lg" style={{ aspectRatio: `${imageW} / ${imageH}`, maxWidth: `calc(${maxHeightVh}vh * ${ratio})` }}>
        <img src={src} alt={alt} className="absolute inset-0 h-full w-full select-none object-fill" draggable={false} />
        <BoxLayer imageW={imageW} imageH={imageH} boxes={boxes} activeKey={activeKey} onActiveChange={onActiveChange} />
        {children}
      </div>
    </div>
  );
}

/** Ảnh cắt vùng hộp từ ảnh gốc (CSS background) — giúp so với ảnh minh hoạ của lớp. */
export function BoxCrop({ src, imageW, imageH, box, size = 44, label }: { src: string; imageW: number; imageH: number; box: Box; size?: number; label: string }) {
  const [x1, y1, x2, y2] = box;
  const bw = Math.max(1, x2 - x1);
  const bh = Math.max(1, y2 - y1);
  const pad = 0.18 * Math.max(bw, bh);
  const side = Math.max(bw, bh) + pad * 2;
  const s = size / side;
  const cx = (x1 + x2) / 2;
  const cy = (y1 + y2) / 2;
  return (
    <span
      role="img"
      aria-label={label}
      className="inline-block shrink-0 rounded-lg border border-paper-line bg-asphalt-900"
      style={{
        width: size,
        height: size,
        backgroundImage: `url("${src}")`,
        backgroundRepeat: "no-repeat",
        backgroundSize: `${imageW * s}px ${imageH * s}px`,
        backgroundPosition: `${-(cx - side / 2) * s}px ${-(cy - side / 2) * s}px`,
        imageRendering: s > 2.5 ? "pixelated" : "auto",
      }}
    />
  );
}

const REVIEW: Record<ReviewStatus, { label: string; tone: "green" | "amber" | "blue"; icon: ReactNode; hint: string }> = {
  auto: { label: "Tự chấp nhận", tone: "green", icon: <ShieldCheck className="h-3 w-3" aria-hidden="true" />, hint: "Mọi biển đều đạt ngưỡng tin cậy" },
  needs_review: { label: "Cần kiểm tra", tone: "amber", icon: <ShieldAlert className="h-3 w-3" aria-hidden="true" />, hint: "Có biển dưới ngưỡng tin cậy, chờ người dùng xác nhận" },
  reviewed: { label: "Đã duyệt", tone: "blue", icon: <CircleCheck className="h-3 w-3" aria-hidden="true" />, hint: "Mọi biển chưa tin cậy đã có phản hồi" },
};

export function ReviewBadge({ status }: { status: ReviewStatus }) {
  const r = REVIEW[status] ?? REVIEW.auto;
  return (
    <Badge tone={r.tone} icon={r.icon} title={r.hint}>
      {r.label}
    </Badge>
  );
}

export const KIND_LABEL: Record<string, string> = { image: "Ảnh", compare: "So sánh", snapshot: "Khung hình" };

/** Dải thông tin của lượt: model, độ trễ, ngưỡng, trạng thái duyệt. */
export function RunMeta({ run, className }: { run: Run; className?: string }) {
  return (
    <dl className={clsx("flex flex-wrap items-center gap-x-5 gap-y-2 text-[12.5px]", className)}>
      <div className="flex items-center gap-1.5">
        <dt className="flex items-center gap-1 text-ink-3">
          <ScanSearch className="h-3.5 w-3.5" aria-hidden="true" />
          Số biển
        </dt>
        <dd className="num font-semibold text-ink">{fmtInt(run.n_detections)}</dd>
      </div>
      <div className="flex items-center gap-1.5">
        <dt className="flex items-center gap-1 text-ink-3">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          Độ trễ suy luận
        </dt>
        <dd className="num font-semibold text-ink">{fmtMs(run.latency_ms)}</dd>
      </div>
      <div className="flex min-w-0 items-center gap-1.5">
        <dt className="flex items-center gap-1 text-ink-3">
          <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
          Model
        </dt>
        <dd className="num min-w-0 truncate font-semibold text-ink" title={run.model_version}>
          {run.model_id}
        </dd>
      </div>
      <div className="flex items-center gap-1.5">
        <dt className="flex items-center gap-1 text-ink-3">
          <Gauge className="h-3.5 w-3.5" aria-hidden="true" />
          Ngưỡng
        </dt>
        <dd className="num font-semibold text-ink">{fmtNum(run.conf, 2)}</dd>
      </div>
      <div className="flex items-center gap-1.5">
        <dt className="text-ink-3">Trạng thái duyệt</dt>
        <dd>
          <ReviewBadge status={run.review_status} />
        </dd>
      </div>
    </dl>
  );
}

function FeedbackButtons({ item, busy, onSet }: { item: DetectionItem; busy: boolean; onSet: (f: Feedback | null) => void }) {
  const btn = "inline-flex min-h-[32px] items-center gap-1 rounded-md border px-2.5 text-[12px] font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-60";
  return (
    <div className="flex items-center gap-1.5" role="group" aria-label={`Phản hồi cho biển ${item.class_code}`}>
      <button
        type="button"
        disabled={busy}
        aria-pressed={item.feedback === "correct"}
        onClick={() => onSet(item.feedback === "correct" ? null : "correct")}
        className={clsx(btn, item.feedback === "correct" ? "border-sign-green-deep bg-sign-green text-white" : "border-paper-line bg-white text-ink-2 hover:border-sign-green hover:text-sign-green-deep")}
      >
        <Check className="h-3.5 w-3.5" aria-hidden="true" />
        Đúng
      </button>
      <button
        type="button"
        disabled={busy}
        aria-pressed={item.feedback === "wrong"}
        onClick={() => onSet(item.feedback === "wrong" ? null : "wrong")}
        className={clsx(btn, item.feedback === "wrong" ? "border-sign-red-deep bg-sign-red text-white" : "border-paper-line bg-white text-ink-2 hover:border-sign-red hover:text-sign-red-deep")}
      >
        <X className="h-3.5 w-3.5" aria-hidden="true" />
        Sai
      </button>
      {busy && <Spinner className="h-3.5 w-3.5 text-ink-3" label="Đang lưu phản hồi" />}
    </div>
  );
}

export function DetectionList({
  run,
  imageSrc,
  activeId,
  onActiveChange,
  onRunChange,
  readOnly,
}: {
  run: Run;
  imageSrc: string;
  activeId: number | null;
  onActiveChange: (id: number | null) => void;
  onRunChange?: (run: Run) => void;
  readOnly?: boolean;
}) {
  const meta = useGroupMeta();
  const toast = useToast();
  const qc = useQueryClient();
  const [pendingId, setPendingId] = useState<number | null>(null);

  const mutation = useMutation({
    mutationFn: (v: { itemId: number; feedback: Feedback | null }) => api.feedback(run.id, v.itemId, v.feedback),
    onMutate: (v) => setPendingId(v.itemId),
    onSuccess: (next, v) => {
      onRunChange?.(next);
      qc.setQueryData(qk.run(next.id), next);
      void qc.invalidateQueries({ queryKey: qk.historyAll, refetchType: "active" });
      void qc.invalidateQueries({ queryKey: qk.statsAll });
      toast.success(v.feedback === null ? "Đã bỏ phản hồi." : v.feedback === "correct" ? "Đã ghi nhận: nhận diện đúng." : "Đã ghi nhận: nhận diện sai.");
    },
    onError: (e) => toast.error(`Không lưu được phản hồi: ${errorMessage(e)}`),
    onSettled: () => setPendingId(null),
  });

  const items = useMemo(() => [...run.items].sort((a, b) => b.score - a.score), [run.items]);

  if (items.length === 0) {
    return (
      <EmptyState title="Không phát hiện biển báo nào" icon={<CircleDashed className="h-5 w-5" />} compact>
        Model không tìm thấy biển nào vượt ngưỡng tin cậy <span className="num">{fmtNum(run.conf, 2)}</span>. Thử hạ ngưỡng, đổi model hoặc dùng ảnh rõ hơn.
      </EmptyState>
    );
  }

  return (
    <ul className="divide-y divide-paper-line/80" aria-label="Danh sách biển phát hiện" data-testid="detection-list">
      {items.map((it) => {
        const active = it.id === activeId;
        const color = meta.color(it.group);
        return (
          <li
            key={it.id}
            data-testid="detection-item"
            onMouseEnter={() => onActiveChange(it.id)}
            onMouseLeave={() => onActiveChange(null)}
            onFocus={() => onActiveChange(it.id)}
            onBlur={() => onActiveChange(null)}
            className={clsx("relative px-4 py-3 transition-colors sm:px-5", active ? "bg-paper-soft" : "bg-white")}
          >
            <span className="absolute inset-y-0 left-0 w-1 transition-opacity" style={{ background: color, opacity: active ? 1 : 0.0 }} aria-hidden="true" />
            <div className="flex gap-3">
              <div className="flex shrink-0 flex-col items-center gap-1">
                <div className="flex gap-1.5">
                  <BoxCrop src={imageSrc} imageW={run.image_w} imageH={run.image_h} box={it.box} label={`Vùng ảnh được nhận diện là ${it.class_code}`} />
                  <SignThumb classId={it.class_id} code={it.class_code} name={it.name_vi} group={it.group} />
                </div>
                <div className="flex w-full justify-between px-0.5 text-[9.5px] font-medium uppercase tracking-wide text-ink-4" aria-hidden="true">
                  <span>Trong ảnh</span>
                  <span>Mẫu</span>
                </div>
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <SignPlate code={it.class_code} group={it.group} />
                  {it.trusted ? (
                    <Badge tone="green" icon={<ShieldCheck className="h-3 w-3" aria-hidden="true" />}>
                      Tin cậy
                    </Badge>
                  ) : (
                    <Badge tone="amber" icon={<ShieldAlert className="h-3 w-3" aria-hidden="true" />}>
                      Cần kiểm tra
                    </Badge>
                  )}
                </div>
                <p className="mt-1 text-[14px] font-semibold leading-snug text-ink">{it.name_vi}</p>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5">
                  <GroupBadge group={it.group} name={it.group_name} />
                  <span className="text-[12px] text-ink-3">{it.name_en}</span>
                </div>
                <div className="mt-2 flex items-center gap-2.5">
                  <div className="h-1.5 w-full min-w-[40px] max-w-[180px] overflow-hidden rounded-full bg-paper-deep" aria-hidden="true">
                    <div className="h-full rounded-full" style={{ width: `${Math.round(it.score * 100)}%`, background: color }} />
                  </div>
                  <span className="num text-[13px] font-semibold text-ink">{fmtPct(it.score, 1)}</span>
                  <span className="whitespace-nowrap text-[11.5px] text-ink-3">độ tin cậy</span>
                </div>
                {it.description && <p className="mt-2 text-[12.5px] leading-relaxed text-ink-2">{it.description}</p>}
                {!readOnly && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1.5">
                    <span className="text-[12px] text-ink-3">Kết quả này:</span>
                    <FeedbackButtons item={it} busy={mutation.isPending && pendingId === it.id} onSet={(f) => !mutation.isPending && mutation.mutate({ itemId: it.id, feedback: f })} />
                  </div>
                )}
              </div>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** Ảnh + danh sách cạnh nhau, dùng ở trang Nhận diện và chi tiết Lịch sử. */
export function RunViewer({ run, imageSrc, onRunChange, readOnly, stacked }: { run: Run; imageSrc: string; onRunChange?: (run: Run) => void; readOnly?: boolean; stacked?: boolean }) {
  const [activeId, setActiveId] = useState<number | null>(null);
  const boxes = useMemo(() => toOverlay(run.items, (i) => run.items[i]!.id), [run.items]);
  return (
    <div className={clsx("grid gap-4", !stacked && "xl:grid-cols-[minmax(0,1.45fr)_minmax(340px,1fr)]")}>
      <div className="min-w-0">
        <DetectionCanvas
          src={imageSrc}
          alt={`Ảnh ${run.image_name} với ${run.n_detections} khung biển báo`}
          imageW={run.image_w}
          imageH={run.image_h}
          boxes={boxes}
          activeKey={activeId}
          onActiveChange={(k) => setActiveId(typeof k === "number" ? k : null)}
        />
        <p className="mt-2 text-[11.5px] text-ink-3">
          Khung liền: biển tin cậy · khung đứt: biển cần kiểm tra · màu theo nhóm biển. Di chuột vào khung hoặc dòng để làm nổi bật.
        </p>
      </div>
      <div className="min-w-0 overflow-hidden rounded-lg border border-paper-line bg-white">
        <DetectionList run={run} imageSrc={imageSrc} activeId={activeId} onActiveChange={setActiveId} onRunChange={onRunChange} readOnly={readOnly} />
      </div>
    </div>
  );
}
