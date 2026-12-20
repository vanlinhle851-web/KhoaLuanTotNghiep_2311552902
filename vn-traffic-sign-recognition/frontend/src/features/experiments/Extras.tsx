/** (h) Tối ưu triển khai · (i) Nhận định + ghi chú · (j) Thư viện hình của từng run. */
import clsx from "clsx";
import { ArrowDownRight, ArrowRight, ArrowUpRight, ChevronLeft, ChevronRight, ExternalLink, Minus, Star } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { NoData } from "@/components/charts";
import { Badge, Card, CardHeader, Modal } from "@/components/ui";
import type { DeploymentRow, ExperimentSummary, Finding } from "@/lib/api/types";
import { fmtDelta, fmtFps, fmtInt, fmtMap, fmtMb, fmtMs, fmtNum, shortId } from "@/lib/format";
import { isNum, METRIC_LABEL, REFERENCE_NOTE } from "./shared";

// ---- (h) triển khai --------------------------------------------------------------------------

const FORMAT_LABEL: Record<string, string> = { pytorch: "PyTorch", onnx: "ONNX Runtime", openvino: "OpenVINO", tensorrt: "TensorRT", engine: "TensorRT" };

export function DeploymentSection({ summary }: { summary: ExperimentSummary }) {
  const rows = summary.deployment ?? [];
  // FPS của bản PyTorch cùng model + cùng thiết bị làm mốc tăng tốc
  const baseFps = useMemo(() => {
    const m = new Map<string, number>();
    for (const r of rows) if (r.format === "pytorch" && isNum(r.fps)) m.set(`${r.model_id}|${r.device}|${r.precision ?? ""}`, r.fps);
    return m;
  }, [rows]);
  const speedup = (r: DeploymentRow): number | null => {
    if (r.format === "pytorch" || !isNum(r.fps)) return null;
    const base = baseFps.get(`${r.model_id}|${r.device}|${r.precision ?? ""}`) ?? [...baseFps.entries()].find(([k]) => k.startsWith(`${r.model_id}|${r.device}|`))?.[1];
    return isNum(base) && base > 0 ? r.fps / base : null;
  };
  const sorted = useMemo(() => [...rows].sort((a, b) => a.model_id.localeCompare(b.model_id) || a.device.localeCompare(b.device) || (a.ms_p50 ?? Infinity) - (b.ms_p50 ?? Infinity)), [rows]);

  return (
    <Card>
      <CardHeader title="Tối ưu triển khai" subtitle="So sánh định dạng suy luận của cùng một model: PyTorch, ONNX Runtime, OpenVINO, TensorRT — độ trễ, tốc độ, dung lượng và mức giữ mAP." />
      {sorted.length === 0 ? (
        <div className="card-pad">
          <NoData title="Chưa có số đo triển khai">Bảng này hiện khi pipeline đã export model sang ONNX / OpenVINO / TensorRT và đo độ trễ từng định dạng. Hiện báo cáo chưa có bản ghi nào.</NoData>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="table" data-testid="deployment-table">
            <caption className="sr-only">So sánh các định dạng triển khai theo model và thiết bị</caption>
            <thead>
              <tr>
                <th scope="col">Model</th>
                <th scope="col">Định dạng</th>
                <th scope="col">Thiết bị</th>
                <th scope="col">Độ chính xác số</th>
                <th scope="col" className="text-right">Dung lượng</th>
                <th scope="col" className="text-right">Độ trễ p50</th>
                <th scope="col" className="text-right">FPS</th>
                <th scope="col" className="text-right" title="Tỉ lệ FPS so với bản PyTorch của cùng model trên cùng thiết bị">So với PyTorch</th>
                <th scope="col" className="text-right">mAP@0.5</th>
                <th scope="col" className="text-right">mAP@0.5:0.95</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((r, i) => {
                const sp = speedup(r);
                return (
                  <tr key={`${r.variant ?? r.model_id}-${r.format}-${r.device}-${r.precision}-${i}`}>
                    <th scope="row">
                      <span className="num text-[12.5px] font-semibold text-ink">{r.model_id}</span>
                    </th>
                    <td className="font-medium">{FORMAT_LABEL[r.format] ?? r.format}</td>
                    <td className="uppercase" title={r.hardware ?? undefined}>{r.device}</td>
                    <td className="num uppercase">{r.precision ?? "—"}</td>
                    <td className="num text-right">{fmtMb(r.size_mb)}</td>
                    <td className="num text-right font-semibold">{fmtMs(r.ms_p50)}</td>
                    <td className="num text-right">{fmtFps(r.fps)}</td>
                    <td className="num text-right">{sp === null ? "—" : `×${fmtNum(sp, 2)}`}</td>
                    <td className="num text-right">{fmtMap(r.map50)}</td>
                    <td className="num text-right">{fmtMap(r.map50_95)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

// ---- (i) nhận định --------------------------------------------------------------------------------

function DeltaChip({ f }: { f: Finding }) {
  if (!isNum(f.delta)) return null;
  const up = f.delta > 0;
  const flat = f.delta === 0;
  return (
    <span
      className={clsx(
        "num inline-flex shrink-0 items-center gap-1 rounded-md border px-2 py-1 text-[13px] font-semibold",
        flat ? "border-paper-line bg-paper-soft text-ink-2" : up ? "border-sign-green/30 bg-sign-green-soft text-sign-green-deep" : "border-sign-red/30 bg-sign-red-soft text-sign-red-deep",
      )}
      aria-label={`Chênh lệch ${fmtDelta(f.delta)} (${flat ? "không đổi" : up ? "tăng" : "giảm"})`}
    >
      {flat ? <Minus className="h-3.5 w-3.5" aria-hidden="true" /> : up ? <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" /> : <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />}
      {fmtDelta(f.delta)}
    </span>
  );
}

export function FindingsSection({ summary }: { summary: ExperimentSummary }) {
  const findings = summary.findings ?? [];
  const notes = summary.notes ?? [];
  // Số "từ → đến" lấy từ chính bảng thí nghiệm khi có (backend làm tròn sẵn 4 chữ số, làm tròn lần nữa sẽ lệch với bảng xếp hạng)
  const exact = (f: Finding, idx: 0 | 1): number | null | undefined => {
    const id = f.compare?.[idx];
    const exp = id ? summary.experiments.find((e) => e.id === id) : undefined;
    const block = f.split === "test" ? exp?.test : f.split === "val" ? exp?.val : undefined;
    const v = block && f.metric ? (block as unknown as Record<string, unknown>)[f.metric] : undefined;
    return isNum(v) ? v : idx === 0 ? f.from : f.to;
  };
  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
      <Card>
        <CardHeader title="Nhận định từ số liệu" subtitle="Sinh tự động từ kết quả đánh giá: mỗi dòng so một thí nghiệm với thí nghiệm gốc của nó." />
        {findings.length === 0 ? (
          <div className="card-pad">
            <NoData title="Chưa có nhận định">Nhận định xuất hiện khi có ít nhất một cặp thí nghiệm (model và thí nghiệm gốc của nó) cùng có số đo để so sánh.</NoData>
          </div>
        ) : (
          <ol className="divide-y divide-paper-line/80" data-testid="findings">
            {findings.map((f, i) => (
              <li key={i} className="flex flex-wrap items-start gap-x-4 gap-y-2 px-4 py-3.5 sm:px-5">
                <span className="num mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-paper-deep text-[11px] font-semibold text-ink-2" aria-hidden="true">
                  {i + 1}
                </span>
                <div className="min-w-0 flex-1 basis-[260px]">
                  <p className="text-[13.5px] leading-relaxed text-ink">
                    {f.recommended && <Star className="mr-1.5 inline h-4 w-4 -translate-y-px text-sign-green" aria-hidden="true" />}
                    {f.text || "(không có mô tả)"}
                  </p>
                  {f.compare && f.compare.length === 2 && (
                    <p className="num mt-1.5 flex flex-wrap items-center gap-1.5 text-[12px] text-ink-3">
                      <span className="rounded bg-paper-deep px-1.5 py-0.5 text-ink-2" title={f.compare[0]}>{shortId(f.compare[0]!)}</span>
                      {isNum(exact(f, 0)) && <span>{fmtMap(exact(f, 0))}</span>}
                      <ArrowRight className="h-3.5 w-3.5" aria-label="so với" />
                      <span className="rounded bg-paper-deep px-1.5 py-0.5 text-ink-2" title={f.compare[1]}>{shortId(f.compare[1]!)}</span>
                      {isNum(exact(f, 1)) && <span className="font-semibold text-ink">{fmtMap(exact(f, 1))}</span>}
                      {f.metric && (
                        <span className="font-sans">
                          · {METRIC_LABEL[f.metric] ?? f.metric}
                          {f.split ? ` (${f.split === "val" ? "validation" : f.split})` : ""}
                        </span>
                      )}
                    </p>
                  )}
                </div>
                <DeltaChip f={f} />
              </li>
            ))}
          </ol>
        )}
      </Card>

      <Card>
        <CardHeader title="Ghi chú phương pháp" />
        <div className="card-pad space-y-3">
          {notes.length === 0 && !summary.selection_rule ? (
            <NoData className="!min-h-[90px]">Báo cáo chưa có ghi chú.</NoData>
          ) : (
            <>
              {summary.selection_rule && (
                <p className="text-[13px] leading-relaxed text-ink-2">
                  <span className="font-semibold text-ink">Quy tắc chọn model: </span>
                  {summary.selection_rule}
                </p>
              )}
              <ul className="space-y-2.5">
                {notes.map((n, i) => (
                  <li key={i} className="relative pl-4 text-[13px] leading-relaxed text-ink-2">
                    <span className="absolute left-0 top-[9px] h-1.5 w-1.5 rounded-full bg-lane" aria-hidden="true" />
                    {n}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </Card>
    </div>
  );
}

// ---- (j) thư viện hình ----------------------------------------------------------------------------

const FIGURE_LABEL: Record<string, string> = {
  results: "Tổng hợp loss và chỉ số theo epoch",
  confusion_matrix: "Ma trận nhầm lẫn",
  confusion_matrix_normalized: "Ma trận nhầm lẫn (chuẩn hoá)",
  pr_curve: "Đường cong Precision–Recall",
  f1_curve: "Đường cong F1 theo ngưỡng",
  p_curve: "Precision theo ngưỡng",
  r_curve: "Recall theo ngưỡng",
  labels: "Phân bố nhãn huấn luyện",
  labels_correlogram: "Tương quan vị trí – kích thước nhãn",
  val_batch0_pred: "Dự đoán trên một lô validation",
  val_batch0_labels: "Nhãn thật của lô validation",
  train_batch0: "Một lô huấn luyện (sau tăng cường)",
};

export function FigureGallery({ summary }: { summary: ExperimentSummary }) {
  const withFigs = summary.experiments.filter((e) => e.figures && Object.keys(e.figures).length > 0);
  const [sel, setSel] = useState("");
  const exp = withFigs.find((e) => e.id === sel) ?? withFigs.find((e) => e.id === summary.recommended) ?? withFigs[0];
  const figs = useMemo(() => Object.entries(exp?.figures ?? {}).map(([key, url]) => ({ key, url, label: FIGURE_LABEL[key] ?? key })), [exp]);
  const [open, setOpen] = useState<number | null>(null);
  const cur = open !== null ? figs[open] : undefined;

  useEffect(() => setOpen(null), [exp?.id]);
  useEffect(() => {
    if (open === null) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") setOpen((i) => (i === null ? i : (i + 1) % figs.length));
      if (e.key === "ArrowLeft") setOpen((i) => (i === null ? i : (i - 1 + figs.length) % figs.length));
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, figs.length]);

  return (
    <Card>
      <CardHeader
        title="Thư viện hình của từng run"
        subtitle="Hình do quá trình huấn luyện/đánh giá sinh ra (kết quả theo epoch, ma trận nhầm lẫn, đường cong PR…). Bấm để mở to."
        actions={
          withFigs.length > 0 && exp ? (
            <div>
              <label htmlFor="fig-model" className="sr-only">
                Chọn run
              </label>
              <select id="fig-model" className="input !min-h-[34px] !py-1 text-[13px]" value={exp.id} onChange={(e) => setSel(e.target.value)}>
                {withFigs.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id} ({fmtInt(Object.keys(e.figures ?? {}).length)} hình)
                  </option>
                ))}
              </select>
            </div>
          ) : undefined
        }
      />
      <div className="card-pad">
        {!exp || figs.length === 0 ? (
          <NoData>Chưa có hình nào được sao chép vào báo cáo.</NoData>
        ) : (
          <>
            {!exp.comparable && (
              <p className="mb-3">
                <Badge tone="violet">{REFERENCE_NOTE}</Badge>
              </p>
            )}
            <ul className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4" data-testid="figure-grid">
              {figs.map((f, i) => (
                <li key={f.key}>
                  <button type="button" onClick={() => setOpen(i)} className="group block w-full overflow-hidden rounded-lg border border-paper-line bg-white text-left transition-shadow hover:shadow-lift" aria-label={`Mở to hình: ${f.label}`}>
                    <span className="block aspect-[4/3] overflow-hidden bg-paper-soft">
                      <img src={f.url} alt={`${f.label} – ${exp.id}`} loading="lazy" decoding="async" className="h-full w-full object-contain transition-transform duration-300 group-hover:scale-[1.03]" />
                    </span>
                    <span className="block border-t border-paper-line px-2.5 py-2 text-[12px] font-medium leading-snug text-ink-2">{f.label}</span>
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>

      <Modal open={!!cur} onClose={() => setOpen(null)} size="xl" title={cur?.label ?? ""} description={exp ? `${exp.id} · hình ${(open ?? 0) + 1}/${figs.length} · dùng phím ← → để chuyển` : undefined}
        footer={
          cur ? (
            <>
              <a href={cur.url} target="_blank" rel="noreferrer noopener" className="btn-ghost btn-sm mr-auto">
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
                Mở ảnh gốc
              </a>
              <button type="button" className="btn-secondary btn-sm" onClick={() => setOpen((i) => (i === null ? i : (i - 1 + figs.length) % figs.length))} disabled={figs.length < 2}>
                <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                Trước
              </button>
              <button type="button" className="btn-secondary btn-sm" onClick={() => setOpen((i) => (i === null ? i : (i + 1) % figs.length))} disabled={figs.length < 2} data-autofocus>
                Sau
                <ChevronRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </>
          ) : undefined
        }
      >
        {cur && (
          <div className="flex justify-center bg-paper-soft p-3">
            <img src={cur.url} alt={`${cur.label} – ${exp?.id ?? ""}`} className="max-h-[72vh] w-auto max-w-full rounded-md bg-white object-contain" />
          </div>
        )}
      </Modal>
    </Card>
  );
}
