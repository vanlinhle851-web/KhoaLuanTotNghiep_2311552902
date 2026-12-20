/** 04 · Kết quả nghiên cứu — số liệu THẬT từ GET /experiments/summary + /experiments/dataset (không có số liệu cứng). */
import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { FlaskConical, RefreshCw } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Card, CardHeader, EmptyState, ErrorState, PageHeader, Segmented, Skeleton, StatTile } from "@/components/ui";
import { isApiError } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { ExperimentSummary } from "@/lib/api/types";
import { fmtInt, fmtMap, fmtWallTime } from "@/lib/format";
import { useDocumentTitle } from "@/lib/hooks";
import { DatasetSection } from "./DatasetSection";
import { DeploymentSection, FigureGallery, FindingsSection } from "./Extras";
import { Leaderboard } from "./Leaderboard";
import { AccuracyLatency, ApBySize, MapByModel, TrainingCurves } from "./ModelCharts";
import { PerClassSection } from "./PerClassSection";
import { isNum, type Split } from "./shared";
import { StudiesSection } from "./Studies";

const TABS = [
  { key: "overview", label: "Tổng quan & xếp hạng" },
  { key: "dataset", label: "Bộ dữ liệu" },
  { key: "tradeoff", label: "Chính xác – tốc độ" },
  { key: "training", label: "Huấn luyện" },
  { key: "classes", label: "Theo lớp biển" },
  { key: "studies", label: "Kiểm chứng giả thuyết" },
] as const;
type TabKey = (typeof TABS)[number]["key"];

function Overview({ summary, split, onSplit }: { summary: ExperimentSummary; split: Split; onSplit: (s: Split) => void }) {
  const exps = summary.experiments;
  const fair = exps.filter((e) => e.comparable);
  const rec = summary.recommended ? exps.find((e) => e.id === summary.recommended) : undefined;
  const bestFair = fair.filter((e) => isNum(e.val?.map50_95)).sort((a, b) => (b.val!.map50_95 ?? 0) - (a.val!.map50_95 ?? 0))[0];
  const env = summary.environment;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatTile label="Model trong báo cáo" value={fmtInt(exps.length)} tone="blue" hint={`${fmtInt(fair.length)} so sánh công bằng · ${fmtInt(exps.length - fair.length)} tham chiếu`} />
        <StatTile
          label="Model khuyến nghị"
          value={rec ? <span className="text-[19px] leading-8">{rec.arch}</span> : "—"}
          tone="green"
          hint={rec ? <span className="num break-all">{rec.id} · {rec.imgsz ?? "?"} px</span> : "Chưa đủ số liệu để chọn"}
        />
        <StatTile label="mAP@0.5:0.95 cao nhất" value={fmtMap(bestFair?.val?.map50_95)} tone="amber" hint={bestFair ? <span>Validation · <span className="num">{bestFair.id}</span> (so sánh công bằng)</span> : "Chưa có model so sánh công bằng có số đo"} />
        <StatTile label="mAP@0.5 của model đó" value={fmtMap(bestFair?.val?.map50)} tone="neutral" hint={summary.generated_at ? `Báo cáo sinh lúc ${fmtWallTime(summary.generated_at)}` : undefined} />
      </div>

      <Leaderboard summary={summary} split={split} onSplit={onSplit} />
      <MapByModel summary={summary} split={split} />
      <FindingsSection summary={summary} />

      {env && Object.keys(env).length > 0 && (
        <Card>
          <CardHeader title="Môi trường thực nghiệm" subtitle="Ghi lại tự động khi sinh báo cáo" />
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2.5 px-4 py-4 text-[12.5px] sm:grid-cols-3 sm:px-5 lg:grid-cols-5">
            {Object.entries(env).map(([k, v]) => (
              <div key={k} className="min-w-0">
                <dt className="num text-ink-3">{k}</dt>
                <dd className="break-words font-semibold text-ink">{v === null || v === "" ? "—" : typeof v === "boolean" ? (v ? "có" : "không") : String(v)}</dd>
              </div>
            ))}
          </dl>
        </Card>
      )}
    </div>
  );
}

function PageSkeleton() {
  return (
    <div className="space-y-4" role="status" aria-label="Đang tải kết quả nghiên cứu">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-[92px] !rounded-plate" />
        ))}
      </div>
      <Skeleton className="h-[280px] !rounded-plate" />
      <Skeleton className="h-[220px] !rounded-plate" />
    </div>
  );
}

export default function ExperimentsPage() {
  useDocumentTitle("Kết quả nghiên cứu");
  const [params, setParams] = useSearchParams();
  const tabParam = params.get("tab");
  const tab: TabKey = TABS.some((t) => t.key === tabParam) ? (tabParam as TabKey) : "overview";
  const [split, setSplit] = useState<Split>("val");

  const summary = useQuery({ queryKey: qk.summary, queryFn: ({ signal }) => api.summary(signal), staleTime: 60_000 });
  const dataset = useQuery({ queryKey: qk.dataset, queryFn: ({ signal }) => api.dataset(signal), staleTime: 5 * 60_000 });

  const setTab = (k: TabKey) => {
    const next = new URLSearchParams(params);
    if (k === "overview") next.delete("tab");
    else next.set("tab", k);
    setParams(next, { replace: true });
  };

  const notReady = (e: unknown) => isApiError(e) && e.code === "REPORT_NOT_READY";
  const refetching = summary.isRefetching || dataset.isRefetching;
  // /experiments/dataset là nguồn chính của tab Bộ dữ liệu; nếu thiếu thì dùng bản sao nằm trong summary.dataset
  const ds = dataset.data ?? summary.data?.dataset ?? null;

  return (
    <>
      <PageHeader
        marker="04"
        title="Kết quả nghiên cứu"
        description="So sánh các kiến trúc Deep Learning đã huấn luyện trên cùng bộ dữ liệu biển báo Việt Nam. Mọi con số đọc trực tiếp từ báo cáo do pipeline thực nghiệm sinh ra; model mới tự xuất hiện khi huấn luyện xong."
        actions={
          <button type="button" className="btn-secondary" onClick={() => { void summary.refetch(); void dataset.refetch(); }} disabled={refetching}>
            <RefreshCw className={clsx("h-4 w-4", refetching && "animate-spin")} aria-hidden="true" />
            Tải lại số liệu
          </button>
        }
      />

      <div className="scroll-thin -mx-3 mb-4 overflow-x-auto px-3 sm:mx-0 sm:px-0">
        <div role="tablist" aria-label="Các phần của kết quả nghiên cứu" className="inline-flex min-w-max gap-1 rounded-xl border border-paper-line bg-white p-1 shadow-plate">
          {TABS.map((t) => {
            const active = t.key === tab;
            return (
              <button
                key={t.key}
                type="button"
                role="tab"
                id={`exp-tab-${t.key}`}
                aria-selected={active}
                aria-controls="exp-panel"
                onClick={() => setTab(t.key)}
                className={clsx("min-h-[38px] whitespace-nowrap rounded-lg px-3.5 text-[13px] font-semibold transition-colors", active ? "bg-asphalt-800 text-white" : "text-ink-3 hover:bg-paper-soft hover:text-ink")}
              >
                {t.label}
              </button>
            );
          })}
        </div>
      </div>

      <div role="tabpanel" id="exp-panel" aria-labelledby={`exp-tab-${tab}`} className={clsx("transition-opacity", refetching && "opacity-60")}>
        {tab === "dataset" ? (
          dataset.isPending && !ds ? (
            <PageSkeleton />
          ) : ds ? (
            <DatasetSection ds={ds} />
          ) : (
            <Card>
              {notReady(dataset.error) ? (
                <EmptyState title="Chưa có báo cáo bộ dữ liệu" icon={<FlaskConical className="h-5 w-5" />}>
                  {isApiError(dataset.error) ? dataset.error.message : null}
                </EmptyState>
              ) : (
                <ErrorState error={dataset.error} onRetry={() => void dataset.refetch()} title="Không tải được thống kê bộ dữ liệu" />
              )}
            </Card>
          )
        ) : summary.isPending ? (
          <PageSkeleton />
        ) : summary.isError ? (
          <Card>
            {notReady(summary.error) ? (
              <EmptyState title="Chưa có báo cáo thực nghiệm" icon={<FlaskConical className="h-5 w-5" />} action={<button type="button" className="btn-secondary" onClick={() => void summary.refetch()}>Kiểm tra lại</button>}>
                {isApiError(summary.error) ? summary.error.message : null}
              </EmptyState>
            ) : (
              <ErrorState error={summary.error} onRetry={() => void summary.refetch()} title="Không tải được kết quả thực nghiệm" />
            )}
          </Card>
        ) : summary.data.experiments.length === 0 ? (
          <Card>
            <EmptyState title="Báo cáo chưa có model nào" icon={<FlaskConical className="h-5 w-5" />}>
              Chưa có thí nghiệm nào hoàn tất. Các model sẽ xuất hiện ở đây khi huấn luyện xong và báo cáo được sinh lại.
            </EmptyState>
          </Card>
        ) : tab === "overview" ? (
          <Overview summary={summary.data} split={split} onSplit={setSplit} />
        ) : tab === "tradeoff" ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-[13px] font-medium text-ink-2">Số đo độ chính xác lấy trên tập</span>
              <Segmented label="Tập số đo" size="sm" value={split} onChange={setSplit} options={[{ value: "val", label: "Validation" }, { value: "test", label: "Test" }]} />
            </div>
            <AccuracyLatency summary={summary.data} split={split} />
            <ApBySize summary={summary.data} split={split} />
            <DeploymentSection summary={summary.data} />
          </div>
        ) : tab === "training" ? (
          <div className="space-y-4">
            <TrainingCurves summary={summary.data} />
            <FigureGallery summary={summary.data} />
          </div>
        ) : tab === "studies" ? (
          <StudiesSection summary={summary.data} />
        ) : (
          <PerClassSection summary={summary.data} />
        )}
      </div>
    </>
  );
}
