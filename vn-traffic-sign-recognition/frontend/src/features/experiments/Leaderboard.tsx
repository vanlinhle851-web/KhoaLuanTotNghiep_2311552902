/** (b) Bảng xếp hạng model — sắp xếp theo từng cột, chuyển validation/test, đánh dấu baseline / khuyến nghị / tham chiếu. */
import clsx from "clsx";
import { ArrowDown, ArrowUp, ArrowUpDown, ExternalLink } from "lucide-react";
import { useMemo, useState } from "react";
import { Callout, Card, CardHeader, Segmented } from "@/components/ui";
import type { Experiment, ExperimentSummary } from "@/lib/api/types";
import { DASH, fmtDuration, fmtFps, fmtInt, fmtMap, fmtNum } from "@/lib/format";
import { isNum, metricsOf, RoleBadges, SPLIT_LABEL, type Split } from "./shared";

type SortDir = "asc" | "desc";
interface Column {
  key: string;
  label: string;
  title?: string;
  numeric: boolean;
  /** hướng "tốt hơn" để tô đậm giá trị tốt nhất trong nhóm so sánh công bằng */
  better?: "high" | "low";
  value: (e: Experiment, split: Split) => number | string | null;
  format: (v: number | string | null) => string;
}

const text = (v: number | string | null) => (v === null || v === "" ? DASH : String(v));
const num = (digits: number) => (v: number | string | null) => (isNum(v) ? fmtNum(v, digits) : DASH);
const map3 = (v: number | string | null) => (isNum(v) ? fmtMap(v) : DASH);

const COLUMNS: Column[] = [
  { key: "arch", label: "Kiến trúc", numeric: false, value: (e) => e.arch, format: text },
  { key: "imgsz", label: "Ảnh vào", title: "Kích thước ảnh đầu vào (px)", numeric: true, value: (e) => e.imgsz, format: (v) => (isNum(v) ? fmtInt(v) : DASH) },
  { key: "map50_95", label: "mAP@0.5:0.95", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.map50_95 ?? null, format: map3 },
  { key: "map50", label: "mAP@0.5", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.map50 ?? null, format: map3 },
  { key: "ap_small", label: "AP nhỏ", title: "AP cho biển nhỏ (< 32 px)", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.ap_small ?? null, format: map3 },
  { key: "ap_medium", label: "AP vừa", title: "AP cho biển vừa (32–96 px)", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.ap_medium ?? null, format: map3 },
  { key: "ap_large", label: "AP lớn", title: "AP cho biển lớn (≥ 96 px)", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.ap_large ?? null, format: map3 },
  { key: "precision", label: "P", title: "Precision tại ngưỡng vận hành", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.precision ?? null, format: map3 },
  { key: "recall", label: "R", title: "Recall tại ngưỡng vận hành", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.recall ?? null, format: map3 },
  { key: "f1", label: "F1", title: "F1 tại ngưỡng vận hành", numeric: true, better: "high", value: (e, s) => metricsOf(e, s)?.f1 ?? null, format: map3 },
  { key: "gpu_ms", label: "GPU (ms)", title: "Độ trễ p50 trên GPU, batch 1", numeric: true, better: "low", value: (e) => e.latency?.gpu?.ms_p50 ?? null, format: num(1) },
  { key: "cpu_ms", label: "CPU (ms)", title: "Độ trễ p50 trên CPU, batch 1", numeric: true, better: "low", value: (e) => e.latency?.cpu?.ms_p50 ?? null, format: num(1) },
  { key: "fps", label: "FPS (GPU)", title: "Khung hình/giây trên GPU, batch 1", numeric: true, better: "high", value: (e) => e.latency?.gpu?.fps ?? null, format: (v) => (isNum(v) ? fmtFps(v) : DASH) },
  { key: "params", label: "Tham số (M)", title: "Số tham số, triệu", numeric: true, better: "low", value: (e) => e.params_m, format: num(2) },
  { key: "size", label: "Kích thước (MB)", title: "Dung lượng file trọng số", numeric: true, better: "low", value: (e) => e.size_mb, format: num(1) },
  { key: "family", label: "Họ kiến trúc", numeric: false, value: (e) => e.family_label, format: text },
];

function compare(a: number | string | null, b: number | string | null, dir: SortDir): number {
  // giá trị trống luôn nằm cuối, bất kể hướng sắp xếp
  const an = a === null || a === "";
  const bn = b === null || b === "";
  if (an && bn) return 0;
  if (an) return 1;
  if (bn) return -1;
  const c = typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b), "vi", { numeric: true });
  return dir === "asc" ? c : -c;
}

function ModelDetail({ exp, summary }: { exp: Experiment; summary: ExperimentSummary }) {
  const t = exp.train;
  const parent = exp.parent ? summary.experiments.find((e) => e.id === exp.parent) : null;
  return (
    <div className="grid gap-x-8 gap-y-4 border-t border-paper-line bg-paper-soft px-4 py-4 sm:px-5 lg:grid-cols-2" data-testid="model-detail">
      <div className="min-w-0 space-y-2">
        <p className="eyebrow">Chi tiết thí nghiệm</p>
        <p className="num break-all text-[14px] font-semibold text-ink">{exp.id}</p>
        <div className="flex flex-wrap gap-1.5">
          <RoleBadges exp={exp} recommended={summary.recommended} />
        </div>
        {exp.hypothesis && (
          <p className="text-[13px] leading-relaxed text-ink-2">
            <span className="font-semibold text-ink">Giả thuyết: </span>
            {exp.hypothesis}
          </p>
        )}
        {exp.parent && (
          <p className="text-[13px] text-ink-2">
            <span className="font-semibold text-ink">So với: </span>
            <span className="num">{exp.parent}</span>
            {parent ? ` (${parent.arch})` : " (chưa có trong báo cáo)"}
          </p>
        )}
        {exp.note && <p className="text-[12.5px] leading-relaxed text-ink-3">{exp.note}</p>}
        {!exp.comparable && (
          <Callout tone="warn" title="Model tham chiếu của bên thứ ba">
            <p>Huấn luyện theo cách chia dữ liệu của tác giả gốc nên ảnh val/test của dự án có thể đã nằm trong tập huấn luyện của họ. Số đo chỉ để tham khảo.</p>
            {exp.provenance && (
              <dl className="mt-1.5 space-y-0.5">
                <div className="flex gap-1.5">
                  <dt className="font-semibold text-ink">Tác giả:</dt>
                  <dd>{exp.provenance.author ?? "không rõ"}</dd>
                </div>
                {exp.provenance.url && (
                  <div className="flex gap-1.5">
                    <dt className="font-semibold text-ink">Nguồn:</dt>
                    <dd className="min-w-0">
                      <a href={exp.provenance.url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1 break-all font-medium text-sign-blue-deep underline-offset-2 hover:underline">
                        {exp.provenance.url}
                        <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                      </a>
                    </dd>
                  </div>
                )}
                {exp.provenance.license && (
                  <div className="flex gap-1.5">
                    <dt className="shrink-0 font-semibold text-ink">Giấy phép:</dt>
                    <dd>{exp.provenance.license}</dd>
                  </div>
                )}
              </dl>
            )}
          </Callout>
        )}
      </div>
      <div className="min-w-0">
        <p className="eyebrow mb-2">Huấn luyện</p>
        {t ? (
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-[12.5px] sm:grid-cols-3">
            {[
              ["Trọng số khởi tạo", exp.pretrained ?? DASH],
              ["Epoch đã chạy", `${fmtInt(t.epochs_ran)}${isNum(t.epochs_max) ? ` / ${fmtInt(t.epochs_max)}` : ""}`],
              ["Epoch tốt nhất", fmtInt(t.best_epoch)],
              ["Thời gian", fmtDuration(t.duration_min)],
              ["Batch", fmtInt(t.batch)],
              ["Seed", fmtInt(t.seed)],
              ["GFLOPs", isNum(exp.gflops) ? fmtNum(exp.gflops, 1) : DASH],
              ["Ngưỡng vận hành", isNum(exp.val?.conf) ? fmtNum(exp.val?.conf, 2) : DASH],
            ].map(([k, v]) => (
              <div key={k}>
                <dt className="text-ink-3">{k}</dt>
                <dd className="num font-semibold text-ink">{v}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="text-[12.5px] leading-relaxed text-ink-3">Không có thông tin huấn luyện trong báo cáo (model không do dự án huấn luyện).</p>
        )}
        {t?.train_args && Object.keys(t.train_args).length > 0 && (
          <p className="mt-3 text-[12.5px] text-ink-2">
            <span className="font-semibold text-ink">Tham số khác mặc định: </span>
            <span className="num">{Object.entries(t.train_args).map(([k, v]) => `${k}=${String(v)}`).join(", ")}</span>
          </p>
        )}
      </div>
    </div>
  );
}

function SortHead({ k, label, title, numeric, sticky, sort, onSort }: { k: string; label: string; title?: string; numeric: boolean; sticky?: boolean; sort: { key: string; dir: SortDir }; onSort: (key: string, numeric: boolean) => void }) {
  const active = sort.key === k;
  return (
    <th scope="col" aria-sort={active ? (sort.dir === "asc" ? "ascending" : "descending") : "none"} className={clsx("!p-0", sticky && "sticky left-0 z-10")}>
      <button type="button" onClick={() => onSort(k, numeric)} title={title ? `${title} — bấm để sắp xếp` : "Bấm để sắp xếp"} className={clsx("flex w-full items-center gap-1 px-3 py-2.5 text-[11px] font-semibold uppercase tracking-[0.06em] hover:text-ink", numeric && !sticky ? "justify-end" : "justify-start", active ? "text-ink" : "text-ink-3")}>
        {label}
        {active ? sort.dir === "asc" ? <ArrowUp className="h-3 w-3" aria-hidden="true" /> : <ArrowDown className="h-3 w-3" aria-hidden="true" /> : <ArrowUpDown className="h-3 w-3 opacity-40" aria-hidden="true" />}
      </button>
    </th>
  );
}

export function Leaderboard({ summary, split, onSplit }: { summary: ExperimentSummary; split: Split; onSplit: (s: Split) => void }) {
  const [sort, setSort] = useState<{ key: string; dir: SortDir }>({ key: "map50_95", dir: "desc" });
  const [openId, setOpenId] = useState<string | null>(null);
  const exps = summary.experiments;

  const rows = useMemo(() => {
    const col = COLUMNS.find((c) => c.key === sort.key);
    const value = (e: Experiment) => (sort.key === "id" ? e.id : col ? col.value(e, split) : null);
    return [...exps].sort((a, b) => compare(value(a), value(b), sort.dir) || a.id.localeCompare(b.id));
  }, [exps, sort, split]);

  // giá trị tốt nhất mỗi cột, chỉ xét model so sánh công bằng và khi có ≥ 2 model có số
  const best = useMemo(() => {
    const out = new Map<string, number>();
    for (const c of COLUMNS) {
      if (!c.better) continue;
      const vals = exps.filter((e) => e.comparable).map((e) => c.value(e, split)).filter(isNum);
      if (vals.length >= 2) out.set(c.key, c.better === "high" ? Math.max(...vals) : Math.min(...vals));
    }
    return out;
  }, [exps, split]);

  // FR-008 / FR-070: model bên thứ ba (source = external) tách khỏi bảng xếp hạng chính, không tham gia sắp xếp
  const ranked = rows.filter((e) => e.source !== "external");
  const references = rows.filter((e) => e.source === "external");
  const hasSplit = exps.some((e) => metricsOf(e, split));
  const toggleSort = (key: string, numeric: boolean) => setSort((s) => (s.key === key ? { key, dir: s.dir === "asc" ? "desc" : "asc" } : { key, dir: numeric ? "desc" : "asc" }));
  const open = openId ? exps.find((e) => e.id === openId) : undefined;

  const renderRow = (e: Experiment, testId: string) => {
    const isOpen = openId === e.id;
    return (
      <tr key={e.id} className={clsx("group cursor-pointer", isOpen && "!bg-sign-blue-soft/60")} onClick={() => setOpenId(isOpen ? null : e.id)} data-testid={testId}>
        <th scope="row" className={clsx("sticky left-0 z-[5] min-w-[190px] max-w-[260px] border-r border-paper-line/70 !whitespace-normal", isOpen ? "!bg-[#F2F8FF]" : "!bg-white group-hover:!bg-paper-soft")}>
          <button type="button" aria-expanded={isOpen} className="num block max-w-full break-all text-left text-[12.5px] font-semibold text-ink hover:text-sign-blue-deep" onClick={(ev) => { ev.stopPropagation(); setOpenId(isOpen ? null : e.id); }}>
            {e.id}
          </button>
          <span className="mt-1 flex flex-wrap gap-1">
            <RoleBadges exp={e} recommended={summary.recommended} />
          </span>
        </th>
        {COLUMNS.map((c) => {
          const v = c.value(e, split);
          const isBest = e.comparable && isNum(v) && best.get(c.key) === v;
          return (
            <td key={c.key} className={clsx(c.numeric ? "num whitespace-nowrap text-right" : c.key === "family" ? "min-w-[230px] text-ink-2" : "min-w-[120px] whitespace-nowrap font-medium text-ink", !e.comparable && c.numeric && "text-ink-3", isBest && "font-semibold text-ink")} title={isBest ? "Tốt nhất trong các model so sánh công bằng" : undefined}>
              {isBest ? <span className="rounded bg-sign-green-soft px-1 py-0.5 ring-1 ring-sign-green/30">{c.format(v)}</span> : c.format(v)}
            </td>
          );
        })}
      </tr>
    );
  };

  return (
    <Card data-testid="leaderboard">
      <CardHeader
        id="leaderboard-title"
        title="Bảng xếp hạng model"
        subtitle={`${fmtInt(ranked.length)} model xếp hạng${references.length ? ` · ${fmtInt(references.length)} model tham chiếu tách riêng` : ""} · số đo trên tập ${SPLIT_LABEL[split].toLowerCase()} · bấm tiêu đề cột để sắp xếp, bấm một dòng để xem chi tiết thí nghiệm.`}
        actions={
          <Segmented
            label="Tập số đo"
            size="sm"
            value={split}
            onChange={onSplit}
            options={[
              { value: "val", label: "Validation" },
              { value: "test", label: "Test" },
            ]}
          />
        }
      />
      {!hasSplit && (
        <div className="px-4 pt-3 sm:px-5">
          <Callout tone="info" title={`Chưa có số đo trên tập ${SPLIT_LABEL[split].toLowerCase()}`}>
            {split === "test" ? "Tập test chỉ được chạy một lần ở bước đánh giá cuối, sau khi đã chọn model trên validation. Các cột độ chính xác sẽ có số khi bước đó hoàn tất." : "Báo cáo chưa có kết quả đánh giá trên validation."}
          </Callout>
        </div>
      )}
      <div className="table-wrap mt-1">
        <table className="table" aria-labelledby="leaderboard-title">
          <thead>
            <tr>
              <SortHead k="id" label="Model" numeric={false} sticky sort={sort} onSort={toggleSort} />
              {COLUMNS.map((c) => (
                <SortHead key={c.key} k={c.key} label={c.label} title={c.title} numeric={c.numeric} sort={sort} onSort={toggleSort} />
              ))}
            </tr>
          </thead>
          <tbody>{ranked.map((e) => renderRow(e, "leaderboard-row"))}</tbody>
          {references.length > 0 && (
            <tbody data-testid="reference-models">
              <tr>
                <th scope="colgroup" colSpan={COLUMNS.length + 1} className="!whitespace-normal border-t-2 border-paper-line !bg-paper-soft text-left text-[12px] font-semibold text-ink-2">
                  Model tham chiếu của bên thứ ba — không xếp hạng, không so sánh công bằng: ảnh val/test của dự án có thể đã nằm trong tập huấn luyện của tác giả gốc.
                </th>
              </tr>
              {references.map((e) => renderRow(e, "reference-row"))}
            </tbody>
          )}
        </table>
      </div>
      {open && <ModelDetail exp={open} summary={summary} />}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-paper-line px-4 py-2.5 text-[11.5px] text-ink-3 sm:px-5">
        <span>
          <span className="rounded bg-sign-green-soft px-1 font-semibold text-ink ring-1 ring-sign-green/30">0,000</span> tốt nhất trong các model so sánh công bằng
        </span>
        <span>“—” chưa có số đo</span>
        {summary.selection_rule && <span>Quy tắc chọn model: {summary.selection_rule}</span>}
      </div>
    </Card>
  );
}
