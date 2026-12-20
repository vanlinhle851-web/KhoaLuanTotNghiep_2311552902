/** (k) Thực nghiệm kiểm chứng giả thuyết: tắt lật ngang (direction_study) và cách chia dữ liệu (leakage_study). */
import clsx from "clsx";
import { ArrowDownRight, ArrowRight, ArrowUpRight, Minus } from "lucide-react";
import { useMemo, type ReactNode } from "react";
import { ChartLegend, NoData, SERIES_COLORS } from "@/components/charts";
import { SignPlate } from "@/components/signs";
import { Card, CardHeader } from "@/components/ui";
import type { DirectionStudy, EvalMetrics, ExperimentSummary, LeakageSide, LeakageStudy } from "@/lib/api/types";
import { fmtDelta, fmtInt, fmtMap, shortId } from "@/lib/format";
import { useGroupMeta } from "@/lib/hooks";
import { isNum } from "./shared";

const BASE_COLOR = SERIES_COLORS[0];
const ABL_COLOR = SERIES_COLORS[1];

/** Chênh lệch có dấu + mũi tên; `goodWhen` cho biết tăng hay giảm là tốt. */
function Delta({ value, goodWhen = "up", digits = 3 }: { value: number | null | undefined; goodWhen?: "up" | "down"; digits?: number }) {
  if (!isNum(value)) return <span className="num text-ink-4">—</span>;
  const flat = value === 0;
  const good = goodWhen === "up" ? value > 0 : value < 0;
  const text = digits === 0 ? `${value > 0 ? "+" : value < 0 ? "−" : ""}${fmtInt(Math.abs(value))}` : fmtDelta(value);
  return (
    <span
      className={clsx(
        "num inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[12px] font-semibold",
        flat ? "border-paper-line bg-paper-soft text-ink-2" : good ? "border-sign-green/30 bg-sign-green-soft text-sign-green-deep" : "border-sign-red/30 bg-sign-red-soft text-sign-red-deep",
      )}
      aria-label={`Chênh lệch ${text} (${flat ? "không đổi" : good ? "tốt hơn" : "kém hơn"})`}
    >
      {flat ? <Minus className="h-3 w-3" aria-hidden="true" /> : value > 0 ? <ArrowUpRight className="h-3 w-3" aria-hidden="true" /> : <ArrowDownRight className="h-3 w-3" aria-hidden="true" />}
      {text}
    </span>
  );
}

function PairTile({ label, hint, from, to, delta }: { label: string; hint?: ReactNode; from: ReactNode; to: ReactNode; delta: ReactNode }) {
  return (
    <div className="rounded-lg border border-paper-line bg-paper-soft/60 px-3.5 py-3">
      <p className="eyebrow !text-ink-3">{label}</p>
      <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="num text-[15px] text-ink-2">{from}</span>
        <ArrowRight className="h-3.5 w-3.5 text-ink-4" aria-label="thành" />
        <span className="num text-[19px] font-semibold text-ink">{to}</span>
        {delta}
      </p>
      {hint && <p className="mt-1 text-[12px] leading-snug text-ink-3">{hint}</p>}
    </div>
  );
}

function DirectionCard({ study }: { study: DirectionStudy }) {
  const meta = useGroupMeta();
  const base = study.models[study.baseline];
  const abl = study.models[study.ablation];
  const rows = useMemo(() => {
    const a = base?.per_class_directional ?? {};
    const b = abl?.per_class_directional ?? {};
    return [...new Set([...Object.keys(a), ...Object.keys(b)])]
      .map((code) => ({ code, base: a[code] ?? null, abl: b[code] ?? null, delta: isNum(a[code]) && isNum(b[code]) ? b[code]! - a[code]! : null }))
      .sort((x, y) => (y.delta ?? -Infinity) - (x.delta ?? -Infinity));
  }, [base, abl]);
  const pairs = useMemo(() => {
    const keys = new Set([...Object.keys(base?.mirror_swaps ?? {}), ...Object.keys(abl?.mirror_swaps ?? {})]);
    return [...keys].map((k) => ({ key: k, label: k.replace("<->", " ↔ "), base: base?.mirror_swaps?.[k] ?? null, abl: abl?.mirror_swaps?.[k] ?? null }));
  }, [base, abl]);
  const splitLabel = study.split === "val" ? "validation" : study.split;

  if (!base || !abl) {
    return (
      <Card>
        <CardHeader title="Tắt lật ngang và các biển có hướng" />
        <div className="card-pad">
          <NoData>Báo cáo có khai báo thực nghiệm này nhưng thiếu số đo của một trong hai model.</NoData>
        </div>
      </Card>
    );
  }

  const swapDelta = isNum(base.mirror_swaps_total) && isNum(abl.mirror_swaps_total) ? abl.mirror_swaps_total - base.mirror_swaps_total : null;
  return (
    <Card data-testid="direction-study">
      <CardHeader
        title="Tắt lật ngang và các biển có hướng"
        subtitle={
          <>
            Biển rẽ trái/phải đổi nghĩa khi ảnh bị lật gương. So <span className="num text-ink-2">{study.baseline}</span> (có lật ngang) với{" "}
            <span className="num text-ink-2">{study.ablation}</span> (tắt lật ngang) trên tập {splitLabel}.
          </>
        }
      />
      <div className="card-pad space-y-5">
        <div className="grid gap-3 md:grid-cols-3">
          <PairTile
            label="mAP@0.5:0.95 · nhóm biển có hướng"
            from={fmtMap(base.directional_map50_95)}
            to={fmtMap(abl.directional_map50_95)}
            delta={<Delta value={study.delta_directional} />}
            hint={isNum(abl.n_directional_in_split) ? `Trung bình ${fmtInt(abl.n_directional_in_split)} lớp có mặt trong tập ${splitLabel}` : undefined}
          />
          <PairTile
            label="mAP@0.5:0.95 · các biển còn lại"
            from={fmtMap(base.other_map50_95)}
            to={fmtMap(abl.other_map50_95)}
            delta={<Delta value={study.delta_other} />}
            hint={isNum(abl.n_other_in_split) ? `Trung bình ${fmtInt(abl.n_other_in_split)} lớp` : undefined}
          />
          <PairTile
            label="Số lần nhầm giữa hai biển gương"
            from={fmtInt(base.mirror_swaps_total)}
            to={fmtInt(abl.mirror_swaps_total)}
            delta={<Delta value={swapDelta} goodWhen="down" digits={0} />}
            hint="Đếm trên ma trận nhầm lẫn tại ngưỡng vận hành; càng ít càng tốt"
          />
        </div>

        <div className="grid gap-5 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
          <div className="min-w-0">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-[13.5px]">AP@0.5:0.95 của từng biển có hướng</h3>
              <ChartLegend
                items={[
                  { key: "base", label: `${shortId(study.baseline)} · có lật ngang`, color: BASE_COLOR },
                  { key: "abl", label: `${shortId(study.ablation)} · tắt lật ngang`, color: ABL_COLOR },
                ]}
              />
            </div>
            {rows.length === 0 ? (
              <NoData className="!min-h-[110px]">Không có lớp biển có hướng nào trong tập {splitLabel}.</NoData>
            ) : (
              <ul className="space-y-2" aria-label="AP của từng biển có hướng, hai model">
                {rows.map((r) => {
                  const sign = meta.signByCode(r.code);
                  return (
                    <li key={r.code} className="grid grid-cols-[112px_minmax(0,1fr)_64px] items-center gap-x-3">
                      <span className="min-w-0" title={sign?.name_vi ?? r.code}>
                        <SignPlate code={r.code} group={sign?.group ?? ""} size="sm" />
                      </span>
                      <span className="min-w-0 space-y-[3px]">
                        {[
                          { v: r.base, color: BASE_COLOR, who: study.baseline },
                          { v: r.abl, color: ABL_COLOR, who: study.ablation },
                        ].map((b) => (
                          <span key={b.who} className="flex items-center gap-2">
                            <span className="h-[9px] min-w-0 flex-1 overflow-hidden rounded-sm bg-paper-deep/70">
                              <span className="block h-full rounded-sm" style={{ width: `${Math.max(0, Math.min(1, b.v ?? 0)) * 100}%`, backgroundColor: b.color }} />
                            </span>
                            <span className="num w-[42px] shrink-0 text-right text-[11.5px] text-ink-2" aria-label={`${b.who}: ${fmtMap(b.v)}`}>
                              {fmtMap(b.v)}
                            </span>
                          </span>
                        ))}
                      </span>
                      <span className="justify-self-end">
                        <Delta value={r.delta} />
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>

          <div className="min-w-0">
            <h3 className="mb-2 text-[13.5px]">Nhầm lẫn theo từng cặp biển gương</h3>
            {pairs.length === 0 ? (
              <NoData className="!min-h-[110px]">Danh mục chưa khai báo cặp biển gương nào.</NoData>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <caption className="sr-only">Số lần nhầm giữa hai biển là ảnh gương của nhau, theo từng model</caption>
                  <thead>
                    <tr>
                      <th scope="col">Cặp biển</th>
                      <th scope="col" className="text-right">{shortId(study.baseline)}</th>
                      <th scope="col" className="text-right">{shortId(study.ablation)}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pairs.map((p) => (
                      <tr key={p.key}>
                        <th scope="row" className="num whitespace-nowrap">{p.label}</th>
                        <td className="num text-right">{fmtInt(p.base)}</td>
                        <td className={clsx("num text-right", isNum(p.base) && isNum(p.abl) && p.abl < p.base && "font-semibold text-sign-green-deep", isNum(p.base) && isNum(p.abl) && p.abl > p.base && "font-semibold text-sign-red-deep")}>{fmtInt(p.abl)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        {study.note && <p className="border-t border-paper-line/80 pt-3 text-[12.5px] leading-relaxed text-ink-3">Lưu ý: {study.note}</p>}
      </div>
    </Card>
  );
}

function pairCount(v: LeakageSide["near_duplicate_pairs"]): number | null {
  if (isNum(v)) return v;
  if (v && typeof v === "object") return Object.values(v).reduce((s, n) => s + (isNum(n) ? n : 0), 0);
  return null;
}

function LeakageCard({ study }: { study: LeakageStudy | null | undefined }) {
  const sides: { key: string; label: string; side: LeakageSide }[] = study
    ? [
        { key: "scene", label: "Chia theo cảnh (cách của dự án)", side: study.scene_split },
        { key: "random", label: "Chia ngẫu nhiên theo ảnh", side: study.random_split },
      ]
    : [];
  const cell = (m: EvalMetrics | null | undefined, k: "map50" | "map50_95") => fmtMap(m?.[k]);
  const gap = (split: "val" | "test") => {
    const a = study?.scene_split[split]?.map50_95;
    const b = study?.random_split[split]?.map50_95;
    return isNum(a) && isNum(b) ? b - a : null;
  };
  return (
    <Card data-testid="leakage-study">
      <CardHeader title="Ảnh hưởng của cách chia dữ liệu" subtitle="Cùng kiến trúc và siêu tham số, chỉ khác cách chia train/val/test — đo mức “rò rỉ” do các khung hình gần trùng nhau." />
      <div className="card-pad">
        {!study ? (
          <NoData title="Chưa có thực nghiệm chia ngẫu nhiên">Phần này xuất hiện khi báo cáo có một model huấn luyện trên cách chia ngẫu nhiên theo ảnh để đối chiếu với cách chia theo cảnh của dự án.</NoData>
        ) : (
          <>
            <div className="table-wrap">
              <table className="table">
                <caption className="sr-only">So sánh số đo của cùng một model giữa hai cách chia dữ liệu</caption>
                <thead>
                  <tr>
                    <th scope="col">Cách chia</th>
                    <th scope="col">Model</th>
                    <th scope="col" className="text-right">Val mAP@0.5</th>
                    <th scope="col" className="text-right">Val mAP@0.5:0.95</th>
                    <th scope="col" className="text-right">Test mAP@0.5</th>
                    <th scope="col" className="text-right">Test mAP@0.5:0.95</th>
                    <th scope="col" className="text-right">Cặp ảnh gần trùng giữa các tập</th>
                  </tr>
                </thead>
                <tbody>
                  {sides.map(({ key, label, side }) => (
                    <tr key={key}>
                      <th scope="row">{label}</th>
                      <td className="num">{side.model_id}</td>
                      <td className="num text-right">{cell(side.val, "map50")}</td>
                      <td className="num text-right">{cell(side.val, "map50_95")}</td>
                      <td className="num text-right">{cell(side.test, "map50")}</td>
                      <td className="num text-right">{cell(side.test, "map50_95")}</td>
                      <td className="num text-right">{fmtInt(pairCount(side.near_duplicate_pairs))}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[12.5px] text-ink-2">
              <span className="flex items-center gap-1.5">Chênh mAP@0.5:0.95 trên validation (ngẫu nhiên − theo cảnh): <Delta value={gap("val")} goodWhen="down" /></span>
              <span className="flex items-center gap-1.5">trên test: <Delta value={gap("test")} goodWhen="down" /></span>
            </p>
            {study.note && <p className="mt-3 border-t border-paper-line/80 pt-3 text-[12.5px] leading-relaxed text-ink-3">Lưu ý: {study.note}</p>}
          </>
        )}
      </div>
    </Card>
  );
}

/** Hai thực nghiệm kiểm chứng; phần nào báo cáo chưa có thì hiện lời giải thích thay vì ẩn đi. */
export function StudiesSection({ summary }: { summary: ExperimentSummary }) {
  return (
    <div className="space-y-4">
      {summary.direction_study ? (
        <DirectionCard study={summary.direction_study} />
      ) : (
        <Card data-testid="direction-study">
          <CardHeader title="Tắt lật ngang và các biển có hướng" subtitle="Biển rẽ trái/phải đổi nghĩa khi ảnh bị lật gương — thực nghiệm này so model gốc với model tắt lật ngang." />
          <div className="card-pad">
            <NoData title="Chưa có cặp thực nghiệm lật ngang">Phần này xuất hiện khi cả model gốc và model huấn luyện với fliplr = 0 đều đã được đánh giá.</NoData>
          </div>
        </Card>
      )}
      <LeakageCard study={summary.leakage_study} />
    </div>
  );
}
