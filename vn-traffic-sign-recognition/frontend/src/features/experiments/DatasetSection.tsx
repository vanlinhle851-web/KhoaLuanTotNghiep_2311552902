/** (a) Tóm tắt bộ dữ liệu + phân bố lớp. Nguồn: GET /experiments/dataset. */
import { useMemo, useState } from "react";
import { BarList, NoData, ORDINAL_BLUES, SegmentedBar } from "@/components/charts";
import { GroupLegend, SignPlate } from "@/components/signs";
import { Callout, Card, CardHeader, Segmented, StatTile } from "@/components/ui";
import type { DatasetStats } from "@/lib/api/types";
import { fmtInt, fmtNum, fmtPct } from "@/lib/format";
import { useGroupMeta } from "@/lib/hooks";

type SplitKey = "train" | "val" | "test";
const SPLITS: { key: SplitKey; label: string }[] = [
  { key: "train", label: "Train" },
  { key: "val", label: "Validation" },
  { key: "test", label: "Test" },
];

function ClassDistribution({ ds }: { ds: DatasetStats }) {
  const meta = useGroupMeta();
  const [scope, setScope] = useState<"boxes" | SplitKey>("boxes");
  const [order, setOrder] = useState<"count" | "code">("count");
  const classes = ds.classes ?? [];

  const rows = useMemo(() => {
    const list = [...classes];
    if (order === "count") list.sort((a, b) => b[scope] - a[scope] || a.code.localeCompare(b.code, "vi", { numeric: true }));
    else list.sort((a, b) => a.group.localeCompare(b.group) || a.code.localeCompare(b.code, "vi", { numeric: true }));
    return list.map((c) => ({
      key: c.id,
      name: `${c.code} – ${c.name_vi} (train ${c.train}, val ${c.val}, test ${c.test})`,
      label: c.name_vi,
      lead: <SignPlate code={c.code} group={c.group} size="sm" className="w-[112px] shrink-0 justify-start" />,
      value: c[scope],
      display: fmtInt(c[scope]),
      color: meta.color(c.group),
      muted: c[scope] === 0,
    }));
  }, [classes, scope, order, meta]);

  const usedGroups = useMemo(() => [...new Set(classes.map((c) => c.group))], [classes]);
  const counts = classes.map((c) => c.boxes).filter((n) => n > 0);
  const imbalance = counts.length ? Math.max(...counts) / Math.min(...counts) : null;

  return (
    <Card>
      <CardHeader
        title="Phân bố số hộp theo lớp"
        subtitle={
          classes.length
            ? `${fmtInt(classes.length)} lớp · màu theo nhóm biển${imbalance ? ` · lớp nhiều nhất gấp ${fmtInt(imbalance)} lần lớp ít nhất` : ""}`
            : undefined
        }
        actions={
          classes.length ? (
            <>
              <Segmented
                label="Phạm vi đếm"
                size="sm"
                value={scope}
                onChange={setScope}
                options={[
                  { value: "boxes", label: "Tất cả" },
                  { value: "train", label: "Train" },
                  { value: "val", label: "Val" },
                  { value: "test", label: "Test" },
                ]}
              />
              <Segmented label="Sắp xếp" size="sm" value={order} onChange={setOrder} options={[{ value: "count", label: "Theo số mẫu" }, { value: "code", label: "Theo nhóm" }]} />
            </>
          ) : undefined
        }
      />
      <div className="card-pad">
        {classes.length === 0 ? (
          <NoData>Báo cáo dữ liệu chưa có thống kê theo lớp.</NoData>
        ) : (
          <>
            <GroupLegend groups={usedGroups} className="mb-3" />
            <div className="scroll-thin max-h-[560px] overflow-y-auto pr-1" tabIndex={0} role="region" aria-label="Danh sách phân bố lớp (cuộn được)">
              <BarList rows={rows} ariaLabel={`Số hộp theo lớp (${scope === "boxes" ? "toàn bộ dữ liệu" : scope})`} labelWidth="minmax(190px, 40%)" dense />
            </div>
          </>
        )}
      </div>
    </Card>
  );
}

export function DatasetSection({ ds }: { ds: DatasetStats }) {
  const meta = useGroupMeta();
  const share = ds.box_size_share;
  const splits = ds.splits ?? {};
  const classes = ds.classes ?? [];
  const totalImages = SPLITS.reduce((s, sp) => s + (splits[sp.key]?.images ?? 0), 0);
  const missing = ds.classes_missing_in ?? {};
  const v = ds.validation;
  const near = ds.near_duplicate_pairs_across_splits;
  const side = ds.box_side_px;
  const groupOf = (code: string) => meta.signByCode(code)?.group ?? classes.find((c) => c.code === code)?.group ?? "";

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatTile label="Số ảnh" value={fmtInt(ds.n_images)} tone="blue" hint={ds.dataset ? `Bộ dữ liệu ${ds.dataset.toUpperCase()}${ds.version ? ` ${ds.version}` : ""}` : undefined} />
        <StatTile label="Số hộp biển báo" value={fmtInt(ds.n_boxes)} tone="amber" hint={ds.n_images ? `${fmtNum(ds.n_boxes / ds.n_images, 2)} hộp/ảnh` : undefined} />
        <StatTile label="Số lớp" value={fmtInt(ds.n_classes)} tone="red" hint={meta.groups.length ? `${meta.groups.length} nhóm biển` : undefined} />
        <StatTile label="Số cảnh" value={fmtInt(ds.n_scenes)} tone="green" hint="Đơn vị để chia tập, tránh rò rỉ giữa các khung liên tiếp" />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader title="Kích thước biển trong ảnh" subtitle="Tỉ lệ hộp theo cạnh hình học (chuẩn COCO: nhỏ < 32 px, vừa 32–96 px, lớn ≥ 96 px)" />
          <div className="card-pad space-y-4">
            {share ? (
              <SegmentedBar
                ariaLabel="Tỉ lệ biển nhỏ, vừa, lớn"
                format={(s) => fmtPct(s, 1)}
                parts={[
                  { key: "s", label: "Nhỏ (< 32 px)", value: share.small_lt32, color: ORDINAL_BLUES[0], textColor: "#0b0b0b" },
                  { key: "m", label: "Vừa (32–96 px)", value: share.medium_32_96, color: ORDINAL_BLUES[1] },
                  { key: "l", label: "Lớn (≥ 96 px)", value: share.large_ge96, color: ORDINAL_BLUES[2] },
                ]}
              />
            ) : (
              <NoData className="!min-h-[90px]">Chưa có thống kê tỉ lệ kích thước hộp.</NoData>
            )}
            {side && (
              <dl className="grid grid-cols-3 gap-x-4 gap-y-2 text-[12.5px] sm:grid-cols-5">
                {[
                  ["Nhỏ nhất", side.min],
                  ["Phân vị 25", side.p25],
                  ["Trung vị", side.median],
                  ["Phân vị 75", side.p75],
                  ["Lớn nhất", side.max],
                ].map(([k, val]) => (
                  <div key={k as string}>
                    <dt className="text-ink-3">{k}</dt>
                    <dd className="num font-semibold text-ink">{fmtNum(val as number, 0)} px</dd>
                  </div>
                ))}
              </dl>
            )}
            {ds.image_sizes && Object.keys(ds.image_sizes).length > 0 && (
              <p className="text-[12.5px] text-ink-2">
                <span className="font-semibold text-ink">Độ phân giải ảnh: </span>
                {Object.entries(ds.image_sizes)
                  .sort((a, b) => b[1] - a[1])
                  .map(([k, n]) => `${k.replace("x", "×")} (${fmtInt(n)} ảnh)`)
                  .join(" · ")}
              </p>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Chia tập theo cảnh" subtitle="Mỗi cảnh (chuỗi khung hình liên tiếp) nằm trọn trong một tập để tránh rò rỉ dữ liệu" />
          {SPLITS.some((sp) => splits[sp.key]) ? (
            <div className="table-wrap">
              <table className="table">
                <caption className="sr-only">Số ảnh, số hộp, số cảnh và số lớp có mặt trong từng tập</caption>
                <thead>
                  <tr>
                    <th scope="col">Tập</th>
                    <th scope="col" className="text-right">Ảnh</th>
                    <th scope="col" className="text-right">Tỉ lệ</th>
                    <th scope="col" className="text-right">Hộp</th>
                    <th scope="col" className="text-right">Cảnh</th>
                    <th scope="col" className="text-right">Lớp có mặt</th>
                  </tr>
                </thead>
                <tbody>
                  {SPLITS.map((sp) => {
                    const s = splits[sp.key];
                    if (!s) return null;
                    const present = classes.length ? classes.filter((c) => c[sp.key] > 0).length : null;
                    return (
                      <tr key={sp.key}>
                        <th scope="row">{sp.label}</th>
                        <td className="num text-right font-semibold">{fmtInt(s.images)}</td>
                        <td className="num text-right">{totalImages ? fmtPct(s.images / totalImages, 1) : "—"}</td>
                        <td className="num text-right">{fmtInt(s.boxes)}</td>
                        <td className="num text-right">{fmtInt(s.scenes)}</td>
                        <td className="num text-right">{present !== null ? `${present}/${ds.n_classes}` : "—"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="card-pad">
              <NoData className="!min-h-[90px]">Chưa có thông tin chia tập.</NoData>
            </div>
          )}
          <div className="space-y-3 border-t border-paper-line px-4 py-3.5 sm:px-5">
            {(["val", "test"] as const).map((k) => {
              const list = missing[k] ?? [];
              return (
                <div key={k}>
                  <p className="text-[12.5px] font-semibold text-ink">
                    Lớp vắng mặt ở {k === "val" ? "validation" : "test"}: <span className="num">{fmtInt(list.length)}</span>
                  </p>
                  {list.length === 0 ? (
                    <p className="text-[12px] text-ink-3">Mọi lớp đều có mặt.</p>
                  ) : (
                    <ul className="mt-1.5 flex flex-wrap gap-1.5" aria-label={`Các lớp không có trong tập ${k}`}>
                      {list.map((code) => (
                        <li key={code} title={meta.signByCode(code)?.name_vi}>
                          <SignPlate code={code} group={groupOf(code)} size="sm" />
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}
            {((missing.val?.length ?? 0) > 0 || (missing.test?.length ?? 0) > 0) && <p className="text-[12px] leading-relaxed text-ink-3">Các lớp hiếm xuất hiện ở quá ít cảnh nên không thể có mặt ở cả ba tập; AP của những lớp này không tính được trên tập tương ứng.</p>}
          </div>
        </Card>
      </div>

      {(v || near) && (
        <Callout tone="info" title="Kiểm tra chất lượng dữ liệu">
          <ul className="mt-0.5 flex flex-wrap gap-x-6 gap-y-1">
            {v && (
              <>
                <li>Ảnh hỏng: <span className="num font-semibold text-ink">{fmtInt(v.corrupt_images?.length ?? 0)}</span></li>
                <li>Thiếu file nhãn: <span className="num font-semibold text-ink">{fmtInt(v.missing_label_files?.length ?? 0)}</span></li>
                <li>Lỗi nhãn: <span className="num font-semibold text-ink">{fmtInt(v.n_label_errors ?? v.label_errors?.length ?? 0)}</span></li>
                <li>Ảnh trùng hoàn toàn: <span className="num font-semibold text-ink">{fmtInt(v.exact_duplicate_images ?? 0)}</span></li>
                <li>Ảnh không có biển: <span className="num font-semibold text-ink">{fmtInt(v.images_without_boxes ?? 0)}</span></li>
              </>
            )}
            {near &&
              Object.entries(near)
                .filter(([k]) => k.includes("~"))
                .map(([k, n]) => (
                  <li key={k}>
                    Cặp gần trùng {k.replace("~", " ↔ ")}: <span className="num font-semibold text-ink">{fmtInt(n)}</span>
                  </li>
                ))}
          </ul>
          {ds.data_hash && <p className="num mt-1 break-all text-[11.5px] text-ink-3">data_hash: {ds.data_hash}</p>}
        </Callout>
      )}

      <ClassDistribution ds={ds} />
    </div>
  );
}
