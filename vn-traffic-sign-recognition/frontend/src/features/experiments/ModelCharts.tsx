/**
 * Biểu đồ so sánh model: (c) mAP theo model, (d) độ chính xác – độ trễ, (e) đường cong huấn luyện, (f) AP theo cỡ vật thể.
 * Quy ước: một trục cho mỗi biểu đồ; màu theo thực thể (không theo thứ hạng); luôn có chú giải khi ≥ 2 chuỗi.
 */
import clsx from "clsx";
import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, LabelList, Line, LineChart, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";
import { ACCENT, AXIS_STROKE, AXIS_TICK, ChartLegend, GRID_STROKE, MAX_SERIES, NoData, ORDINAL_BLUES, SERIES_COLORS, TipBox } from "@/components/charts";
import { Card, CardHeader, Segmented } from "@/components/ui";
import type { CurveKey, Experiment, ExperimentSummary, LatencyDevice } from "@/lib/api/types";
import { fmtFps, fmtInt, fmtMap, fmtMs, fmtNum, shortId } from "@/lib/format";
import { expLabel, isNum, metricsOf, REFERENCE_NOTE, SPLIT_LABEL, type Split } from "./shared";

// ---- cột ngang theo nhóm (dùng cho mAP theo model và AP theo cỡ vật thể) ---------------------

interface SeriesDef {
  key: string;
  label: string;
  color: string;
}

function GroupedBars({ rows, series, ariaLabel }: { rows: ({ id: string; label: string; comparable: boolean } & Record<string, number | string | boolean | null>)[]; series: SeriesDef[]; ariaLabel: string }) {
  const rowH = 14 * series.length + 22;
  const height = rows.length * rowH + 34;
  return (
    <div role="img" aria-label={ariaLabel}>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 52, bottom: 0, left: 4 }} barCategoryGap={10} barGap={2}>
          <CartesianGrid horizontal={false} stroke={GRID_STROKE} />
          <XAxis type="number" domain={[0, 1]} ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]} tickFormatter={(v: number) => fmtNum(v, 1)} tick={AXIS_TICK} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} />
          <YAxis type="category" dataKey="label" width={148} tick={{ ...AXIS_TICK, fill: "#454b54" }} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} interval={0} />
          <Tooltip
            cursor={{ fill: "rgba(21,24,28,0.04)" }}
            content={({ active, payload }) => {
              const row = payload?.[0]?.payload as (typeof rows)[number] | undefined;
              if (!active || !row) return null;
              return (
                <TipBox
                  title={row.id}
                  rows={series.map((s) => ({ key: s.key, label: s.label, value: fmtMap(row[s.key] as number | null), color: s.color, mark: "box" as const }))}
                  footer={row.comparable ? undefined : REFERENCE_NOTE}
                />
              );
            }}
          />
          {series.map((s) => (
            <Bar key={s.key} dataKey={s.key} name={s.label} fill={s.color} barSize={12} radius={[0, 4, 4, 0]} isAnimationActive={false}>
              <LabelList dataKey={s.key} position="right" formatter={(v: number | null) => (isNum(v) ? fmtMap(v) : "")} style={{ fontSize: 10.5, fill: "#454b54", fontFamily: '"JetBrains Mono", monospace' }} />
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function refFootnote(exps: Experiment[]) {
  return exps.some((e) => !e.comparable) ? <p className="mt-2 text-[11.5px] text-ink-3">※ {REFERENCE_NOTE}: model có sẵn của bên thứ ba, số đo chỉ để tham khảo.</p> : null;
}

/** (c) mAP theo model. */
export function MapByModel({ summary, split }: { summary: ExperimentSummary; split: Split }) {
  const exps = summary.experiments.filter((e) => isNum(metricsOf(e, split)?.map50_95) || isNum(metricsOf(e, split)?.map50));
  const rows = [...exps]
    .sort((a, b) => (metricsOf(b, split)?.map50_95 ?? -1) - (metricsOf(a, split)?.map50_95 ?? -1))
    .map((e) => ({ id: e.id, label: expLabel(e), comparable: e.comparable, map50: metricsOf(e, split)?.map50 ?? null, map50_95: metricsOf(e, split)?.map50_95 ?? null }));
  const series: SeriesDef[] = [
    { key: "map50", label: "mAP@0.5", color: ORDINAL_BLUES[0] },
    { key: "map50_95", label: "mAP@0.5:0.95", color: ORDINAL_BLUES[2] },
  ];
  return (
    <Card>
      <CardHeader title="mAP theo model" subtitle={`Tập ${SPLIT_LABEL[split].toLowerCase()} · sắp theo mAP@0.5:0.95 giảm dần`} />
      <div className="card-pad">
        {rows.length === 0 ? (
          <NoData>Chưa có model nào có số đo mAP trên tập {SPLIT_LABEL[split].toLowerCase()}.</NoData>
        ) : (
          <>
            <ChartLegend items={series.map((s) => ({ key: s.key, label: s.label, color: s.color }))} className="mb-2" />
            <GroupedBars rows={rows} series={series} ariaLabel={`Biểu đồ cột mAP@0.5 và mAP@0.5:0.95 của ${rows.length} model trên tập ${SPLIT_LABEL[split]}`} />
            {refFootnote(exps)}
          </>
        )}
      </div>
    </Card>
  );
}

/** (f) AP theo cỡ vật thể. */
export function ApBySize({ summary, split }: { summary: ExperimentSummary; split: Split }) {
  const exps = summary.experiments.filter((e) => {
    const m = metricsOf(e, split);
    return isNum(m?.ap_small) || isNum(m?.ap_medium) || isNum(m?.ap_large);
  });
  const rows = exps.map((e) => {
    const m = metricsOf(e, split);
    return { id: e.id, label: expLabel(e), comparable: e.comparable, ap_small: m?.ap_small ?? null, ap_medium: m?.ap_medium ?? null, ap_large: m?.ap_large ?? null };
  });
  const series: SeriesDef[] = [
    { key: "ap_small", label: "Biển nhỏ (< 32 px)", color: ORDINAL_BLUES[0] },
    { key: "ap_medium", label: "Biển vừa (32–96 px)", color: ORDINAL_BLUES[1] },
    { key: "ap_large", label: "Biển lớn (≥ 96 px)", color: ORDINAL_BLUES[2] },
  ];
  const share = summary.dataset?.box_size_share;
  return (
    <Card>
      <CardHeader
        title="AP theo cỡ vật thể"
        subtitle={`AP@0.5:0.95 tách theo kích thước hộp (chuẩn COCO) · tập ${SPLIT_LABEL[split].toLowerCase()}${share ? ` · ${fmtNum(share.small_lt32 * 100, 1)}% hộp trong dữ liệu là biển nhỏ` : ""}`}
      />
      <div className="card-pad">
        {rows.length === 0 ? (
          <NoData>Chưa có số đo AP theo cỡ vật thể trên tập {SPLIT_LABEL[split].toLowerCase()}.</NoData>
        ) : (
          <>
            <ChartLegend items={series.map((s) => ({ key: s.key, label: s.label, color: s.color }))} className="mb-2" />
            <GroupedBars rows={rows} series={series} ariaLabel={`Biểu đồ AP theo cỡ vật thể (nhỏ, vừa, lớn) của ${rows.length} model`} />
            {refFootnote(exps)}
          </>
        )}
      </div>
    </Card>
  );
}

// ---- (d) độ chính xác – độ trễ ------------------------------------------------------------------

const DEVICE_LABEL: Record<LatencyDevice, string> = { gpu: "GPU (FP32)", gpu_fp16: "GPU (FP16)", cpu: "CPU" };

export function AccuracyLatency({ summary, split }: { summary: ExperimentSummary; split: Split }) {
  const exps = summary.experiments;
  const devices = (["gpu", "gpu_fp16", "cpu"] as LatencyDevice[]).filter((d) => exps.some((e) => isNum(e.latency?.[d]?.ms_p50) || isNum(e.latency?.[d]?.fps)));
  const [deviceSel, setDevice] = useState<LatencyDevice>("gpu");
  const [xMode, setXMode] = useState<"ms" | "fps">("ms");
  const device = devices.includes(deviceSel) ? deviceSel : devices[0];

  const families = useMemo(() => [...new Set(exps.map((e) => e.family_label ?? "Khác"))], [exps]);
  const familyColor = (f: string) => SERIES_COLORS[Math.min(families.indexOf(f), MAX_SERIES - 1)] ?? ACCENT;

  const points = device
    ? exps.flatMap((e) => {
        const lat = e.latency?.[device];
        const x = xMode === "ms" ? lat?.ms_p50 : lat?.fps;
        const y = metricsOf(e, split)?.map50_95;
        if (!isNum(x) || !isNum(y)) return [];
        return [{ id: e.id, short: `${shortId(e.id)}${e.comparable ? "" : " ※"}`, arch: e.arch, x, y, z: isNum(e.params_m) ? e.params_m : 0, params: e.params_m, family: e.family_label ?? "Khác", comparable: e.comparable, ms: lat?.ms_p50 ?? null, fps: lat?.fps ?? null, hardware: lat?.hardware ?? null }];
      })
    : [];
  const hasParams = points.some((p) => isNum(p.params));
  const usedFamilies = families.filter((f) => points.some((p) => p.family === f));
  const ys = points.map((p) => p.y);
  const yMin = ys.length ? Math.max(0, Math.floor((Math.min(...ys) - 0.05) * 10) / 10) : 0;
  const yMax = ys.length ? Math.min(1, Math.ceil((Math.max(...ys) + 0.05) * 10) / 10) : 1;

  return (
    <Card>
      <CardHeader
        title="Độ chính xác – độ trễ"
        subtitle={`Trục dọc: mAP@0.5:0.95 (${SPLIT_LABEL[split].toLowerCase()}) · trục ngang: ${xMode === "ms" ? "độ trễ p50 mỗi ảnh (ms, thấp hơn là nhanh hơn)" : "số khung hình/giây (cao hơn là nhanh hơn)"}${hasParams ? " · điểm càng to càng nhiều tham số" : ""}`}
        actions={
          devices.length > 0 ? (
            <>
              {devices.length > 1 && device && <Segmented label="Thiết bị đo" size="sm" value={device} onChange={setDevice} options={devices.map((d) => ({ value: d, label: DEVICE_LABEL[d] }))} />}
              <Segmented label="Đơn vị trục ngang" size="sm" value={xMode} onChange={setXMode} options={[{ value: "ms", label: "ms" }, { value: "fps", label: "FPS" }]} />
            </>
          ) : undefined
        }
      />
      <div className="card-pad">
        {devices.length === 0 ? (
          <NoData title="Chưa có benchmark độ trễ">
            Biểu đồ đánh đổi độ chính xác – tốc độ cần số đo độ trễ (p50, FPS) của từng model. Phần này sẽ tự hiện sau khi chạy bước đo độ trễ của pipeline (<span className="num">ml/benchmark.py</span>) và sinh lại báo cáo. Hiện báo cáo có {fmtInt(exps.length)} model, chưa model nào có số đo độ trễ.
          </NoData>
        ) : points.length === 0 ? (
          <NoData>Chưa có model nào vừa có độ trễ trên {device ? DEVICE_LABEL[device] : "thiết bị này"} vừa có mAP trên tập {SPLIT_LABEL[split].toLowerCase()}.</NoData>
        ) : (
          <>
            <ChartLegend items={usedFamilies.map((f) => ({ key: f, label: f, color: familyColor(f), mark: "dot" as const }))} className="mb-2" label="Chú giải họ kiến trúc" />
            <div role="img" aria-label={`Biểu đồ phân tán độ chính xác theo độ trễ của ${points.length} model trên ${device ? DEVICE_LABEL[device] : ""}`}>
              <ResponsiveContainer width="100%" height={360}>
                <ScatterChart margin={{ top: 16, right: 28, bottom: 28, left: 6 }}>
                  <CartesianGrid stroke={GRID_STROKE} />
                  <XAxis type="number" dataKey="x" name={xMode} tick={AXIS_TICK} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} domain={["auto", "auto"]} tickFormatter={(v: number) => fmtNum(v, v < 10 ? 1 : 0)} label={{ value: xMode === "ms" ? "Độ trễ p50 (ms)" : "FPS", position: "insideBottom", offset: -14, fontSize: 11.5, fill: "#676d77" }} />
                  <YAxis type="number" dataKey="y" tick={AXIS_TICK} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} domain={[yMin, yMax]} tickFormatter={(v: number) => fmtNum(v, 2)} width={44} />
                  <ZAxis type="number" dataKey="z" range={hasParams ? [90, 520] : [130, 130]} />
                  <Tooltip
                    cursor={{ strokeDasharray: "0", stroke: AXIS_STROKE }}
                    content={({ active, payload }) => {
                      const p = payload?.[0]?.payload as (typeof points)[number] | undefined;
                      if (!active || !p) return null;
                      return (
                        <TipBox
                          title={p.id}
                          rows={[
                            { key: "y", label: `mAP@0.5:0.95 (${SPLIT_LABEL[split].toLowerCase()})`, value: fmtMap(p.y), color: familyColor(p.family), mark: "dot" },
                            { key: "ms", label: "độ trễ p50", value: fmtMs(p.ms) },
                            { key: "fps", label: "FPS", value: fmtFps(p.fps) },
                            { key: "params", label: "triệu tham số", value: isNum(p.params) ? fmtNum(p.params, 2) : "—" },
                          ]}
                          footer={
                            <>
                              {p.arch} · {p.family}
                              {p.hardware ? ` · ${p.hardware}` : ""}
                              {!p.comparable && <span className="block">{REFERENCE_NOTE}</span>}
                            </>
                          }
                        />
                      );
                    }}
                  />
                  {usedFamilies.map((f) => (
                    <Scatter key={f} name={f} data={points.filter((p) => p.family === f)} fill={familyColor(f)} stroke="#ffffff" strokeWidth={2} isAnimationActive={false}>
                      <LabelList dataKey="short" position="top" offset={10} style={{ fontSize: 11, fill: "#15181c", fontWeight: 600 }} />
                    </Scatter>
                  ))}
                </ScatterChart>
              </ResponsiveContainer>
            </div>
            {points.some((p) => !p.comparable) && <p className="mt-1 text-[11.5px] text-ink-3">※ {REFERENCE_NOTE}.</p>}
          </>
        )}
      </div>
    </Card>
  );
}

// ---- (e) đường cong huấn luyện ---------------------------------------------------------------------

const CURVE_PANELS: { key: CurveKey; title: string; digits: number }[] = [
  { key: "val_map50_95", title: "mAP@0.5:0.95 trên validation", digits: 3 },
  { key: "val_map50", title: "mAP@0.5 trên validation", digits: 3 },
  { key: "train_box_loss", title: "Loss hộp (train)", digits: 3 },
  { key: "train_cls_loss", title: "Loss phân loại (train)", digits: 3 },
  { key: "train_loss", title: "Loss tổng (train)", digits: 3 },
  { key: "val_box_loss", title: "Loss hộp (validation)", digits: 3 },
  { key: "val_cls_loss", title: "Loss phân loại (validation)", digits: 3 },
];

function hasCurve(e: Experiment, key: CurveKey): boolean {
  return !!e.curves?.[key]?.some((v) => isNum(v));
}

function CurvePanel({ title, digits, metric, exps, colorOf }: { title: string; digits: number; metric: CurveKey; exps: Experiment[]; colorOf: (id: string) => string }) {
  const withData = exps.filter((e) => hasCurve(e, metric));
  const data = useMemo(() => {
    const byEpoch = new Map<number, Record<string, number | null>>();
    for (const e of withData) {
      const c = e.curves!;
      const ys = c[metric] ?? [];
      c.epoch.forEach((ep, i) => {
        const row = byEpoch.get(ep) ?? { epoch: ep };
        row[e.id] = ys[i] ?? null;
        byEpoch.set(ep, row);
      });
    }
    return [...byEpoch.values()].sort((a, b) => (a.epoch as number) - (b.epoch as number));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [withData.map((e) => e.id).join("|"), metric]);

  const maxEpoch = data.length ? (data[data.length - 1]!.epoch as number) : 1;
  const step = maxEpoch <= 20 ? 5 : maxEpoch <= 60 ? 10 : maxEpoch <= 160 ? 20 : 50;
  const xTicks = [1, ...Array.from({ length: Math.floor(maxEpoch / step) }, (_, i) => (i + 1) * step)];
  let yMax = 0;
  for (const row of data) for (const e of withData) if (isNum(row[e.id]) && (row[e.id] as number) > yMax) yMax = row[e.id] as number;
  const yDigits = yMax >= 20 ? 0 : yMax >= 4 ? 1 : 2;

  return (
    <figure className="min-w-0 rounded-lg border border-paper-line/80 p-3">
      <figcaption className="mb-1 text-[12.5px] font-semibold text-ink">{title}</figcaption>
      <div role="img" aria-label={`${title} theo epoch của ${withData.length} model`}>
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={data} margin={{ top: 6, right: 12, bottom: 16, left: 0 }}>
            <CartesianGrid stroke={GRID_STROKE} vertical={false} />
            <XAxis dataKey="epoch" type="number" domain={[1, maxEpoch]} ticks={xTicks} tick={AXIS_TICK} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} allowDecimals={false} label={{ value: "Epoch", position: "insideBottom", offset: -8, fontSize: 11, fill: "#676d77" }} />
            <YAxis tick={AXIS_TICK} axisLine={false} tickLine={false} width={40} tickFormatter={(v: number) => fmtNum(v, yDigits)} domain={["auto", "auto"]} />
            <Tooltip
              cursor={{ stroke: AXIS_STROKE, strokeWidth: 1 }}
              content={({ active, payload, label }) => {
                if (!active || !payload?.length) return null;
                return <TipBox title={`Epoch ${label}`} rows={withData.map((e) => ({ key: e.id, label: e.id, value: fmtNum((payload.find((p) => p.dataKey === e.id)?.value as number | null | undefined) ?? null, digits), color: colorOf(e.id), mark: "line" as const }))} />;
              }}
            />
            {withData.map((e) => (
              <Line key={e.id} type="monotone" dataKey={e.id} name={e.id} stroke={colorOf(e.id)} strokeWidth={2} dot={false} activeDot={{ r: 4, stroke: "#ffffff", strokeWidth: 2 }} connectNulls isAnimationActive={false} strokeLinecap="round" strokeLinejoin="round" />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      {withData.length < exps.length && <p className="mt-1 text-[11px] text-ink-3">Không có chuỗi này cho: {exps.filter((e) => !withData.includes(e)).map((e) => shortId(e.id)).join(", ")}.</p>}
    </figure>
  );
}

export function TrainingCurves({ summary }: { summary: ExperimentSummary }) {
  const candidates = useMemo(() => summary.experiments.filter((e) => e.curves && e.curves.epoch?.length > 0), [summary.experiments]);
  // Màu gắn với model khi được chọn và giữ nguyên tới khi bỏ chọn (bỏ một model không đổi màu các model còn lại).
  const [slots, setSlots] = useState<Record<string, number>>(() => Object.fromEntries(candidates.slice(0, Math.min(4, MAX_SERIES)).map((e, i) => [e.id, i])));
  const selected = candidates.filter((e) => slots[e.id] !== undefined);
  const colorOf = (id: string) => SERIES_COLORS[slots[id] ?? 0] ?? ACCENT;
  const full = selected.length >= MAX_SERIES;

  const toggle = (id: string) =>
    setSlots((cur) => {
      if (cur[id] !== undefined) {
        const { [id]: _removed, ...rest } = cur;
        return rest;
      }
      const used = new Set(Object.values(cur));
      const free = SERIES_COLORS.findIndex((_, i) => !used.has(i));
      return free < 0 ? cur : { ...cur, [id]: free };
    });

  const panels = CURVE_PANELS.filter((p) => selected.some((e) => hasCurve(e, p.key)));

  return (
    <Card>
      <CardHeader title="Đường cong huấn luyện" subtitle={`Loss và mAP theo epoch · chọn tối đa ${MAX_SERIES} model để chồng lên nhau (mỗi chỉ số một biểu đồ, một trục).`} />
      <div className="card-pad space-y-4">
        {candidates.length === 0 ? (
          <NoData>Chưa có nhật ký huấn luyện (results.csv) cho model nào trong báo cáo.</NoData>
        ) : (
          <>
            <div role="group" aria-label="Chọn model hiển thị đường cong" className="flex flex-wrap gap-2">
              {candidates.map((e) => {
                const on = slots[e.id] !== undefined;
                return (
                  <button
                    key={e.id}
                    type="button"
                    aria-pressed={on}
                    disabled={!on && full}
                    onClick={() => toggle(e.id)}
                    title={!on && full ? `Đã chọn tối đa ${MAX_SERIES} model` : e.id}
                    className={clsx(
                      "inline-flex min-h-[34px] items-center gap-2 rounded-full border px-3 text-[12.5px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-45",
                      on ? "border-asphalt-600 bg-white text-ink shadow-plate" : "border-paper-line bg-paper-soft text-ink-3 hover:text-ink",
                    )}
                  >
                    <span className="h-[3px] w-4 rounded-full" style={{ background: on ? colorOf(e.id) : "#c9c6bd" }} aria-hidden="true" />
                    <span className="num">{expLabel(e)}</span>
                  </button>
                );
              })}
            </div>
            {selected.length === 0 ? (
              <NoData title="Chưa chọn model nào">Chọn ít nhất một model ở trên để xem đường cong.</NoData>
            ) : panels.length === 0 ? (
              <NoData>Các model đã chọn không có chuỗi loss/mAP nào.</NoData>
            ) : (
              <div className="grid gap-3 lg:grid-cols-2">
                {panels.map((p) => (
                  <CurvePanel key={p.key} title={p.title} digits={p.digits} metric={p.key} exps={selected} colorOf={colorOf} />
                ))}
              </div>
            )}
            {selected.some((e) => !e.comparable) && <p className="text-[11.5px] text-ink-3">※ {REFERENCE_NOTE}: đường cong của model tham chiếu lấy từ nhật ký của tác giả gốc (tập validation của họ).</p>}
          </>
        )}
      </div>
    </Card>
  );
}
