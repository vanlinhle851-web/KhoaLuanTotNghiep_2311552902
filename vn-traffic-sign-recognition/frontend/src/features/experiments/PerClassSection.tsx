/** (g) AP theo từng lớp của model được chọn — bảng kèm cột ngang, lọc theo nhóm, sắp theo AP để thấy lớp khó. */
import clsx from "clsx";
import { useMemo, useState } from "react";
import { NoData } from "@/components/charts";
import { GroupGlyph, SignPlate, SignThumb } from "@/components/signs";
import { Card, CardHeader, Segmented } from "@/components/ui";
import type { ExperimentSummary, PerClassRow } from "@/lib/api/types";
import { fmtInt, fmtMap } from "@/lib/format";
import { useGroupMeta } from "@/lib/hooks";
import { isNum, REFERENCE_NOTE } from "./shared";

type Order = "hard" | "easy" | "n";

export function PerClassSection({ summary }: { summary: ExperimentSummary }) {
  const meta = useGroupMeta();
  const perClass = summary.per_class ?? {};
  const ids = summary.experiments.map((e) => e.id).filter((id) => perClass[id]?.rows?.length);
  const [modelSel, setModel] = useState<string>("");
  const modelId = ids.includes(modelSel) ? modelSel : (ids.includes(summary.recommended ?? "") ? summary.recommended! : ids[0]) ?? "";
  const [group, setGroup] = useState<string>("");
  const [order, setOrder] = useState<Order>("hard");
  const [metric, setMetric] = useState<"ap50_95" | "ap50">("ap50_95");

  const block = perClass[modelId];
  const exp = summary.experiments.find((e) => e.id === modelId);
  const allRows = block?.rows ?? [];
  const groups = useMemo(() => [...new Set(allRows.map((r) => r.group))], [allRows]);

  const rows = useMemo(() => {
    const list = allRows.filter((r) => !group || r.group === group);
    const val = (r: PerClassRow) => r[metric];
    return [...list].sort((a, b) => {
      if (order === "n") return (b.n_gt ?? 0) - (a.n_gt ?? 0);
      const av = val(a);
      const bv = val(b);
      if (!isNum(av) && !isNum(bv)) return 0;
      if (!isNum(av)) return 1;
      if (!isNum(bv)) return -1;
      return order === "hard" ? av - bv : bv - av;
    });
  }, [allRows, group, order, metric]);

  const classId = (r: PerClassRow): number | null => {
    const n = Number(r.id);
    if (r.id !== undefined && r.id !== "" && Number.isInteger(n)) return n;
    return meta.signByCode(r.code)?.id ?? null;
  };

  const totalClasses = summary.dataset?.n_classes ?? null;
  const absent = totalClasses !== null && allRows.length > 0 ? totalClasses - allRows.length : null;

  return (
    <Card>
      <CardHeader
        title="AP theo từng lớp biển"
        subtitle={
          block
            ? `Tập ${block.split === "test" ? "test" : "validation"} · ${fmtInt(allRows.length)} lớp có mẫu${absent ? ` · ${fmtInt(absent)} lớp vắng mặt ở tập này nên không tính được AP` : ""}`
            : undefined
        }
      />
      {ids.length === 0 ? (
        <div className="card-pad">
          <NoData>Chưa có kết quả đánh giá theo lớp cho model nào.</NoData>
        </div>
      ) : (
        <>
          <div className="flex flex-wrap items-end gap-x-4 gap-y-3 border-b border-paper-line/80 px-4 py-3 sm:px-5">
            <div className="min-w-[220px] flex-1 sm:max-w-sm">
              <label htmlFor="pc-model" className="label">
                Model
              </label>
              <select id="pc-model" className="input" value={modelId} onChange={(e) => setModel(e.target.value)}>
                {ids.map((id) => {
                  const e = summary.experiments.find((x) => x.id === id);
                  return (
                    <option key={id} value={id}>
                      {id}
                      {e && !e.comparable ? " (tham chiếu)" : ""}
                      {summary.recommended === id ? " (khuyến nghị)" : ""}
                    </option>
                  );
                })}
              </select>
            </div>
            <div>
              <p className="label">Chỉ số vẽ cột</p>
              <Segmented label="Chỉ số vẽ cột" size="sm" value={metric} onChange={setMetric} options={[{ value: "ap50_95", label: "AP@0.5:0.95" }, { value: "ap50", label: "AP@0.5" }]} />
            </div>
            <div>
              <p className="label">Sắp xếp</p>
              <Segmented
                label="Sắp xếp"
                size="sm"
                value={order}
                onChange={setOrder}
                options={[
                  { value: "hard", label: "Lớp khó trước" },
                  { value: "easy", label: "Lớp dễ trước" },
                  { value: "n", label: "Theo số mẫu" },
                ]}
              />
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 px-4 pt-3 sm:px-5" role="group" aria-label="Lọc theo nhóm biển">
            <button type="button" aria-pressed={group === ""} onClick={() => setGroup("")} className={clsx("inline-flex min-h-[30px] items-center rounded-full border px-3 text-[12px] font-medium", group === "" ? "border-asphalt-800 bg-asphalt-800 text-white" : "border-paper-line bg-white text-ink-2 hover:border-asphalt-300")}>
              Tất cả nhóm
            </button>
            {groups.map((g) => (
              <button key={g} type="button" aria-pressed={group === g} onClick={() => setGroup(group === g ? "" : g)} className={clsx("inline-flex min-h-[30px] items-center gap-1.5 rounded-full border px-3 text-[12px] font-medium", group === g ? "border-asphalt-800 bg-asphalt-800 text-white" : "border-paper-line bg-white text-ink-2 hover:border-asphalt-300")}>
                <GroupGlyph group={g} color={meta.color(g)} />
                {meta.name(g)}
              </button>
            ))}
          </div>
          {exp && !exp.comparable && <p className="px-4 pt-2 text-[11.5px] text-ink-3 sm:px-5">※ {REFERENCE_NOTE}.</p>}
          {rows.length === 0 ? (
            <div className="card-pad">
              <NoData>Không có lớp nào thuộc nhóm đã chọn trong kết quả của model này.</NoData>
            </div>
          ) : (
            <div className="table-wrap mt-3">
              <table className="table" data-testid="per-class-table">
                <caption className="sr-only">AP theo từng lớp của model {modelId}</caption>
                <thead>
                  <tr>
                    <th scope="col" className="w-10 text-right">#</th>
                    <th scope="col">Lớp biển</th>
                    <th scope="col" className="text-right" title="Số hộp nhãn thật trong tập đánh giá">Số mẫu</th>
                    <th scope="col" className="min-w-[180px]">{metric === "ap50_95" ? "AP@0.5:0.95" : "AP@0.5"}</th>
                    <th scope="col" className="text-right">AP@0.5:0.95</th>
                    <th scope="col" className="text-right">AP@0.5</th>
                    <th scope="col" className="text-right">P</th>
                    <th scope="col" className="text-right">R</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => {
                    const v = r[metric];
                    const cid = classId(r);
                    return (
                      <tr key={r.code}>
                        <td className="num text-right text-ink-3">{i + 1}</td>
                        <th scope="row">
                          <span className="flex min-w-[220px] items-center gap-2.5">
                            {cid !== null && <SignThumb classId={cid} code={r.code} name={r.name_vi} group={r.group} size={30} />}
                            <span className="min-w-0">
                              <SignPlate code={r.code} group={r.group} size="sm" />
                              <span className="mt-0.5 block truncate text-[12.5px] font-normal text-ink-2">{r.name_vi}</span>
                            </span>
                          </span>
                        </th>
                        <td className="num text-right">{fmtInt(r.n_gt)}</td>
                        <td>
                          <span className="relative block h-[10px] w-full rounded-r-[4px] bg-paper-deep/60" role="img" aria-label={`${metric === "ap50_95" ? "AP@0.5:0.95" : "AP@0.5"} ${fmtMap(v)}`}>
                            {isNum(v) && <span className="absolute inset-y-0 left-0 rounded-r-[4px]" style={{ width: `${Math.max(0, Math.min(1, v)) * 100}%`, minWidth: v > 0 ? 2 : 0, background: meta.color(r.group) }} />}
                          </span>
                        </td>
                        <td className={clsx("num text-right", metric === "ap50_95" && "font-semibold")}>{fmtMap(r.ap50_95)}</td>
                        <td className={clsx("num text-right", metric === "ap50" && "font-semibold")}>{fmtMap(r.ap50)}</td>
                        <td className="num text-right">{fmtMap(r.precision)}</td>
                        <td className="num text-right">{fmtMap(r.recall)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
