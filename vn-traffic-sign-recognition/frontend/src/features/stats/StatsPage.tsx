/** 07 · Thống kê — GET /stats/overview?days=&mine= (số liệu thật từ CSDL, phạm vi theo quyền). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { BarChart3, ScanSearch } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS_STROKE, AXIS_TICK, BarList, ChartLegend, GRID_STROKE, NoData, SegmentedBar, SERIES_COLORS, TipBox } from "@/components/charts";
import { SignPlate } from "@/components/signs";
import { Card, CardHeader, EmptyState, ErrorState, PageHeader, Segmented, Skeleton, StatTile } from "@/components/ui";
import { api, qk } from "@/lib/api/endpoints";
import type { StatsOverview } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtDayShort, fmtInt, fmtMs, fmtNum, fmtPct, readableOn } from "@/lib/format";
import { useDocumentTitle, useGroupMeta } from "@/lib/hooks";

const DAY_OPTIONS = ["7", "14", "30", "90"] as const;
type DayOpt = (typeof DAY_OPTIONS)[number];

const RUN_COLOR = SERIES_COLORS[0];
const DET_COLOR = SERIES_COLORS[1];

function DailyChart({ data }: { data: StatsOverview["by_day"] }) {
  const empty = data.every((d) => d.runs === 0 && d.detections === 0);
  if (data.length === 0 || empty) return <NoData>Không có lượt nhận diện nào trong khoảng thời gian này.</NoData>;
  const showDots = data.length <= 31;
  return (
    <>
      <ChartLegend
        className="mb-2"
        items={[
          { key: "runs", label: "Lượt nhận diện", color: RUN_COLOR, mark: "line" },
          { key: "detections", label: "Số biển phát hiện", color: DET_COLOR, mark: "line" },
        ]}
      />
      <div role="img" aria-label={`Biểu đồ đường số lượt nhận diện và số biển phát hiện theo ngày, ${data.length} ngày gần nhất`}>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={data} margin={{ top: 8, right: 16, bottom: 4, left: 0 }}>
            <CartesianGrid stroke={GRID_STROKE} vertical={false} />
            <XAxis dataKey="date" tickFormatter={fmtDayShort} tick={AXIS_TICK} axisLine={{ stroke: AXIS_STROKE }} tickLine={false} minTickGap={24} />
            <YAxis allowDecimals={false} tick={AXIS_TICK} axisLine={false} tickLine={false} width={36} tickFormatter={(v: number) => fmtInt(v)} />
            <Tooltip
              cursor={{ stroke: AXIS_STROKE, strokeWidth: 1 }}
              content={({ active, payload, label }) => {
                const row = payload?.[0]?.payload as StatsOverview["by_day"][number] | undefined;
                if (!active || !row) return null;
                return (
                  <TipBox
                    title={`Ngày ${fmtDayShort(String(label))} (UTC)`}
                    rows={[
                      { key: "runs", label: "lượt nhận diện", value: fmtInt(row.runs), color: RUN_COLOR, mark: "line" },
                      { key: "detections", label: "biển phát hiện", value: fmtInt(row.detections), color: DET_COLOR, mark: "line" },
                    ]}
                  />
                );
              }}
            />
            <Line type="linear" dataKey="runs" stroke={RUN_COLOR} strokeWidth={2} dot={showDots ? { r: 3, fill: RUN_COLOR, stroke: "#fff", strokeWidth: 1.5 } : false} activeDot={{ r: 5, stroke: "#fff", strokeWidth: 2 }} isAnimationActive={false} />
            <Line type="linear" dataKey="detections" stroke={DET_COLOR} strokeWidth={2} dot={showDots ? { r: 3, fill: DET_COLOR, stroke: "#fff", strokeWidth: 1.5 } : false} activeDot={{ r: 5, stroke: "#fff", strokeWidth: 2 }} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-2 text-[12.5px] text-ink-2">
        <summary className="cursor-pointer select-none font-medium text-ink-3 hover:text-ink">Xem dạng bảng</summary>
        <div className="table-wrap scroll-thin mt-2 max-h-[240px] overflow-y-auto rounded-lg border border-paper-line">
          <table className="table">
            <caption className="sr-only">Số lượt và số biển theo ngày</caption>
            <thead>
              <tr>
                <th scope="col">Ngày (UTC)</th>
                <th scope="col" className="text-right">Lượt</th>
                <th scope="col" className="text-right">Biển</th>
              </tr>
            </thead>
            <tbody>
              {[...data].reverse().map((d) => (
                <tr key={d.date}>
                  <th scope="row" className="num">{fmtDayShort(d.date)}</th>
                  <td className="num text-right">{fmtInt(d.runs)}</td>
                  <td className="num text-right">{fmtInt(d.detections)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}

function StatsBody({ s, days }: { s: StatsOverview; days: number }) {
  const meta = useGroupMeta();
  const fb = s.feedback;
  const nFb = fb.correct + fb.wrong;
  const topClasses = s.by_class.slice(0, 10);
  const reviewTotal = s.review.auto + s.review.needs_review + s.review.reviewed;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" data-testid="stats-tiles">
        <StatTile label="Lượt nhận diện" value={fmtInt(s.total_runs)} tone="blue" hint="Tổng từ trước tới nay" />
        <StatTile label="Biển đã phát hiện" value={fmtInt(s.total_detections)} tone="amber" hint={s.total_runs ? `${fmtNum(s.total_detections / s.total_runs, 2)} biển/lượt` : undefined} />
        <StatTile label="Độ trễ trung bình" value={fmtNum(s.avg_latency_ms, s.avg_latency_ms < 100 ? 1 : 0)} unit="ms" tone="neutral" hint="Thời gian suy luận của model mỗi lượt" />
        <StatTile label="Biển cần kiểm tra" value={fmtInt(s.low_confidence_items)} tone="red" hint={s.total_detections ? `${fmtPct(s.low_confidence_items / s.total_detections, 1)} số biển dưới ngưỡng tin cậy` : "Biển dưới ngưỡng tin cậy"} />
        <StatTile label="Tỉ lệ phản hồi đúng" value={fb.confirmed_precision === null ? "—" : fmtPct(fb.confirmed_precision, 1)} tone="green" hint={nFb ? `${fmtInt(fb.correct)} đúng · ${fmtInt(fb.wrong)} sai (theo người dùng)` : "Chưa có phản hồi Đúng/Sai nào"} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader title="Hoạt động theo ngày" subtitle={`${days} ngày gần nhất · ngày tính theo giờ UTC của máy chủ`} />
          <div className="card-pad">
            <DailyChart data={s.by_day} />
          </div>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader title="Theo nhóm biển" subtitle="Tỉ lệ số biển đã phát hiện" />
            <div className="card-pad">
              {s.by_group.length === 0 ? (
                <NoData className="!min-h-[100px]">Chưa phát hiện biển nào.</NoData>
              ) : (
                <SegmentedBar
                  ariaLabel="Tỉ lệ biển phát hiện theo nhóm"
                  format={(share, v) => `${fmtInt(v)} (${fmtPct(share)})`}
                  parts={[...s.by_group].sort((a, b) => b.count - a.count).map((g) => ({ key: g.group, label: g.group_name, value: g.count, color: g.color, textColor: readableOn(g.color) }))}
                />
              )}
            </div>
          </Card>
          <Card>
            <CardHeader title="Trạng thái duyệt" subtitle="Số lượt theo kết quả kiểm tra độ tin cậy" />
            <div className="card-pad">
              {reviewTotal === 0 ? (
                <NoData className="!min-h-[100px]">Chưa có lượt nào.</NoData>
              ) : (
                <SegmentedBar
                  ariaLabel="Số lượt theo trạng thái duyệt"
                  format={(_s, v) => fmtInt(v)}
                  parts={[
                    { key: "auto", label: "Tự chấp nhận", value: s.review.auto, color: "#079455" },
                    { key: "needs_review", label: "Cần kiểm tra", value: s.review.needs_review, color: "#F79009", textColor: "#15181c" },
                    { key: "reviewed", label: "Đã duyệt", value: s.review.reviewed, color: "#1570EF" },
                  ]}
                />
              )}
            </div>
          </Card>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader title="Lớp biển gặp nhiều nhất" subtitle={s.by_class.length > 10 ? `10 lớp đứng đầu trong ${fmtInt(s.by_class.length)} lớp đã gặp` : `${fmtInt(s.by_class.length)} lớp đã gặp`} />
          <div className="card-pad">
            {topClasses.length === 0 ? (
              <NoData>Chưa phát hiện biển nào.</NoData>
            ) : (
              <>
                <BarList
                  ariaLabel="Số lần phát hiện theo lớp biển"
                  labelWidth="minmax(190px, 48%)"
                  rows={topClasses.map((c) => ({
                    key: c.class_id,
                    name: `${c.code} – ${c.name_vi}, độ tin cậy trung bình ${fmtPct(c.avg_score, 1)}`,
                    label: c.name_vi,
                    lead: <SignPlate code={c.code} group={c.group} size="sm" className="w-[112px] shrink-0 justify-start" />,
                    value: c.count,
                    display: fmtInt(c.count),
                    color: meta.color(c.group),
                    trail: <span className="w-[52px] text-right text-[11.5px] font-normal text-ink-3" title="Độ tin cậy trung bình">{fmtPct(c.avg_score)}</span>,
                  }))}
                />
                <p className="mt-2 text-right text-[11.5px] text-ink-3">Số lần phát hiện · độ tin cậy trung bình</p>
              </>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Theo model" subtitle="Số lượt, độ trễ và số biển trung bình của từng model" />
          {s.by_model.length === 0 ? (
            <div className="card-pad">
              <NoData>Chưa có lượt nào.</NoData>
            </div>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <caption className="sr-only">Thống kê theo model</caption>
                <thead>
                  <tr>
                    <th scope="col">Model</th>
                    <th scope="col" className="text-right">Lượt</th>
                    <th scope="col" className="text-right">Độ trễ TB</th>
                    <th scope="col" className="text-right">Biển/lượt</th>
                  </tr>
                </thead>
                <tbody>
                  {s.by_model.map((m) => (
                    <tr key={m.model_id}>
                      <th scope="row">
                        <span className="num break-all text-[12.5px] font-semibold text-ink">{m.model_id}</span>
                      </th>
                      <td className="num text-right font-semibold">{fmtInt(m.runs)}</td>
                      <td className="num text-right">{fmtMs(m.avg_latency_ms)}</td>
                      <td className="num text-right">{fmtNum(m.avg_detections, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

export default function StatsPage() {
  useDocumentTitle("Thống kê");
  const { isAdmin } = useAuth();
  const [days, setDays] = useState<DayOpt>("14");
  const [scope, setScope] = useState<"all" | "mine">("all");
  const mine = isAdmin && scope === "mine";
  const q = useQuery({ queryKey: qk.stats(Number(days), mine), queryFn: ({ signal }) => api.stats(Number(days), mine, signal), placeholderData: keepPreviousData });

  return (
    <>
      <PageHeader
        marker="07"
        title="Thống kê"
        description={isAdmin ? (mine ? "Số liệu từ các lượt nhận diện của riêng tài khoản này." : `Số liệu toàn hệ thống${q.data?.users ? ` · ${fmtInt(q.data.users)} tài khoản` : ""}.`) : "Số liệu tổng hợp từ các lượt nhận diện của bạn."}
      />

      {/* một hàng bộ lọc phía trên, áp dụng cho mọi biểu đồ bên dưới */}
      <div className="mb-4 flex flex-wrap items-center gap-x-5 gap-y-3">
        <div className="flex items-center gap-2.5">
          <span className="text-[13px] font-medium text-ink-2" id="stats-days-label">Biểu đồ theo ngày</span>
          <Segmented label="Khoảng thời gian của biểu đồ theo ngày" value={days} onChange={setDays} options={DAY_OPTIONS.map((d) => ({ value: d, label: `${d} ngày` }))} />
        </div>
        {isAdmin && (
          <div className="flex items-center gap-2.5">
            <span className="text-[13px] font-medium text-ink-2">Phạm vi</span>
            <Segmented label="Phạm vi dữ liệu" value={scope} onChange={setScope} options={[{ value: "all", label: "Toàn hệ thống" }, { value: "mine", label: "Của tôi" }]} />
          </div>
        )}
      </div>

      {q.isPending ? (
        <div className="space-y-4" role="status" aria-label="Đang tải thống kê">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
            {Array.from({ length: 5 }, (_, i) => (
              <Skeleton key={i} className="h-[96px] !rounded-plate" />
            ))}
          </div>
          <Skeleton className="h-[320px] !rounded-plate" />
        </div>
      ) : q.isError ? (
        <Card>
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title="Không tải được thống kê" />
        </Card>
      ) : q.data.total_runs === 0 ? (
        <Card>
          <EmptyState
            title={mine ? "Tài khoản này chưa có lượt nhận diện nào" : "Chưa có dữ liệu để thống kê"}
            icon={<BarChart3 className="h-5 w-5" />}
            action={
              <Link to="/detect" className="btn-primary">
                <ScanSearch className="h-4 w-4" aria-hidden="true" />
                Nhận diện một ảnh
              </Link>
            }
          >
            Thống kê được tính từ các lượt nhận diện đã lưu trong lịch sử.
          </EmptyState>
        </Card>
      ) : (
        <div className={clsx("transition-opacity", q.isPlaceholderData && "opacity-60")}>
          <StatsBody s={q.data} days={Number(days)} />
        </div>
      )}
    </>
  );
}
