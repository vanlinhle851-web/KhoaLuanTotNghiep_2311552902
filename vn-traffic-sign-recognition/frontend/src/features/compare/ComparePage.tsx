/** 02 · So sánh đa kiến trúc — POST /compare: 2–4 model trên cùng một ảnh, khung kết quả cạnh nhau + bảng đối chiếu. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { AlertTriangle, Check, Columns3, GitCompareArrows, Minus } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ConfSlider, ImageDropzone, ModelFlags, clampConf, modelLatency } from "@/components/detection/controls";
import { BoxCrop, DetectionCanvas } from "@/components/detection/RunViewer";
import type { OverlayBox } from "@/components/detection/BoxLayer";
import { SignPlate } from "@/components/signs";
import { Badge, Callout, Card, CardHeader, EmptyState, ErrorState, LoadingBlock, PageHeader, Segmented, Spinner } from "@/components/ui";
import { api, qk } from "@/lib/api/endpoints";
import type { Box, CompareError, CompareResponse, DetectionItem, ModelInfo, Run } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtInt, fmtMap, fmtMs, fmtNum, fmtPct } from "@/lib/format";
import { pickUsableModels, useDocumentTitle, useModels, useObjectUrl } from "@/lib/hooks";

const MIN_MODELS = 2;
const MAX_MODELS = 4;
const MATCH_IOU = 0.5;
const NO_RUNS: Run[] = [];
const NO_ERRORS: CompareError[] = [];

function iou(a: Box, b: Box): number {
  const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]);
  const h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  if (w <= 0 || h <= 0) return 0;
  const inter = w * h;
  return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter);
}

/** Một vật thể trên ảnh = cụm các hộp chồng nhau (IoU ≥ 0,5) của các model khác nhau. */
interface Cluster {
  id: number;
  ref: Box;
  byRun: (DetectionItem | null)[];
}

/** Gom hộp của mọi model thành cụm theo vị trí (chỉ để trình bày đối chiếu; không thay đổi kết quả của server). */
function clusterRuns(runs: Run[]): Cluster[] {
  const all = runs.flatMap((r, ri) => r.items.map((it) => ({ it, ri }))).sort((a, b) => b.it.score - a.it.score);
  const clusters: Cluster[] = [];
  for (const { it, ri } of all) {
    let best: Cluster | null = null;
    let bestIou = MATCH_IOU;
    for (const c of clusters) {
      if (c.byRun[ri]) continue;
      const v = iou(c.ref, it.box);
      if (v >= bestIou) {
        best = c;
        bestIou = v;
      }
    }
    if (best) best.byRun[ri] = it;
    else {
      const byRun: (DetectionItem | null)[] = runs.map(() => null);
      byRun[ri] = it;
      clusters.push({ id: clusters.length, ref: it.box, byRun });
    }
  }
  // sắp theo vị trí đọc ảnh: trên → dưới, trái → phải
  return clusters.sort((a, b) => a.ref[1] - b.ref[1] || a.ref[0] - b.ref[0]).map((c, i) => ({ ...c, id: i }));
}

function agreement(c: Cluster): "all" | "partial" | "conflict" {
  const present = c.byRun.filter((x): x is DetectionItem => !!x);
  const classes = new Set(present.map((p) => p.class_id));
  if (classes.size > 1) return "conflict";
  return present.length === c.byRun.length ? "all" : "partial";
}

function ModelCheckCard({ model, checked, disabled, onToggle }: { model: ModelInfo; checked: boolean; disabled: boolean; onToggle: () => void }) {
  const lat = modelLatency(model);
  return (
    <label
      className={clsx(
        "relative flex cursor-pointer gap-3 rounded-lg border p-3 transition-colors",
        checked ? "border-sign-blue bg-sign-blue-soft/60 ring-1 ring-sign-blue" : "border-paper-line bg-white hover:border-asphalt-300",
        disabled && !checked && "cursor-not-allowed opacity-55",
      )}
    >
      <input type="checkbox" className="peer sr-only" checked={checked} disabled={disabled && !checked} onChange={onToggle} />
      <span className={clsx("mt-0.5 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded border peer-focus-visible:ring-2 peer-focus-visible:ring-sign-blue peer-focus-visible:ring-offset-2", checked ? "border-sign-blue-deep bg-sign-blue text-white" : "border-asphalt-300 bg-white")} aria-hidden="true">
        {checked && <Check className="h-3.5 w-3.5" strokeWidth={3} />}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block break-words text-[13.5px] font-semibold leading-snug text-ink">{model.name}</span>
        <span className="num mt-0.5 block truncate text-[11px] text-ink-3">{model.id}</span>
        <span className="num mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-[12px] text-ink-2">
          <span>mAP@0.5:0.95 {fmtMap(model.metrics?.map50_95)}{model.metrics?.split ? ` (${model.metrics.split})` : ""}</span>
          <span>{lat ? `${fmtMs(lat.ms)} (${lat.device})` : "chưa đo độ trễ"}</span>
        </span>
        <span className="mt-1.5 flex flex-wrap gap-1">
          <ModelFlags model={model} />
        </span>
      </span>
    </label>
  );
}

export default function ComparePage() {
  useDocumentTitle("So sánh đa kiến trúc");
  const { isAdmin } = useAuth();
  const qc = useQueryClient();
  const models = useModels();
  const { usable } = pickUsableModels(models.data?.items);

  const [selected, setSelected] = useState<string[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [confMode, setConfMode] = useState<"own" | "shared">("own");
  const [conf, setConf] = useState(0.25);
  const [result, setResult] = useState<{ data: CompareResponse; file: File; ids: string[] } | null>(null);
  const [activeCluster, setActiveCluster] = useState<number | null>(null);
  const previewUrl = useObjectUrl(file);
  const resultUrl = useObjectUrl(result?.file ?? null);

  // Bỏ các model không còn bật; lần đầu tự chọn sẵn tối đa 2 model đầu danh sách.
  const [seeded, setSeeded] = useState(false);
  useEffect(() => {
    if (!models.data) return;
    const ids = new Set(usable.map((m) => m.id));
    setSelected((cur) => {
      const kept = cur.filter((id) => ids.has(id));
      if (!seeded && kept.length === 0 && usable.length >= MIN_MODELS) return usable.slice(0, 2).map((m) => m.id);
      return kept.length === cur.length ? cur : kept;
    });
    setSeeded(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [models.data]);

  const mutation = useMutation({
    mutationFn: (v: { file: File; ids: string[]; conf: number | null }) => api.compare(v.file, v.file.name, v.ids, v.conf),
    onSuccess: (data, v) => {
      setResult({ data, file: v.file, ids: v.ids });
      setActiveCluster(null);
      void qc.invalidateQueries({ queryKey: qk.historyAll });
      void qc.invalidateQueries({ queryKey: qk.statsAll });
    },
  });

  const toggle = (id: string) => setSelected((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : cur.length >= MAX_MODELS ? cur : [...cur, id]));
  const countOk = selected.length >= MIN_MODELS && selected.length <= MAX_MODELS;
  const canRun = !!file && countOk && !mutation.isPending;
  const run = () => {
    if (!file || !countOk || mutation.isPending) return;
    mutation.mutate({ file, ids: selected, conf: confMode === "shared" ? conf : null });
  };

  const runs = result?.data.runs ?? NO_RUNS;
  const failures = result?.data.errors ?? NO_ERRORS;
  const clusters = useMemo(() => clusterRuns(runs), [runs]);
  const modelName = (id: string) => models.data?.items.find((m) => m.id === id)?.name ?? id;

  const perRun = useMemo(
    () =>
      runs.map((r, ri) => {
        const mine = clusters.filter((c) => c.byRun[ri]);
        // biển model này thấy mà ít nhất một model khác không thấy (hoặc gán lớp khác)
        const unique = mine.filter((c) => c.byRun.some((other, oi) => oi !== ri && (!other || other.class_id !== c.byRun[ri]!.class_id)));
        const missed = clusters.filter((c) => !c.byRun[ri]);
        const avg = r.items.length ? r.items.reduce((s, it) => s + it.score, 0) / r.items.length : null;
        const boxes: OverlayBox[] = mine.map((c) => {
          const it = c.byRun[ri]!;
          return { key: c.id, box: it.box, group: it.group, code: it.class_code, name: it.name_vi, score: it.score, trusted: it.trusted };
        });
        return { run: r, unique, missed, avg, boxes, lowConf: r.items.filter((it) => !it.trusted).length };
      }),
    [runs, clusters],
  );

  const disagreeCount = clusters.filter((c) => agreement(c) !== "all").length;

  // Mỗi model đã yêu cầu giữ đúng một ô theo thứ tự chọn: kết quả, hoặc thẻ lỗi nếu model đó thất bại.
  const panels = useMemo(() => {
    const order = result?.ids ?? [];
    const known = new Set(order);
    const extra = [...perRun.map((p) => p.run.model_id), ...failures.map((f) => f.model_id)].filter((id) => !known.has(id));
    return [...order, ...new Set(extra)].map((id) => ({
      id,
      ok: perRun.find((p) => p.run.model_id === id) ?? null,
      error: failures.find((f) => f.model_id === id) ?? null,
    }));
  }, [result?.ids, perRun, failures]);

  return (
    <>
      <PageHeader marker="02" title="So sánh đa kiến trúc" description="Chạy 2–4 model trên cùng một ảnh để đối chiếu trực tiếp: mỗi model một khung kết quả, kèm bảng so sánh số biển, độ trễ và những biển model này thấy mà model kia bỏ sót." />

      {models.isPending ? (
        <Card>
          <LoadingBlock label="Đang tải danh sách model…" />
        </Card>
      ) : models.isError ? (
        <Card>
          <ErrorState error={models.error} onRetry={() => void models.refetch()} title="Không tải được danh sách model" />
        </Card>
      ) : usable.length < MIN_MODELS ? (
        <Card data-testid="compare-needs-models">
          <EmptyState
            title="Cần ít nhất 2 model đang bật để so sánh"
            icon={<Columns3 className="h-5 w-5" />}
            action={
              isAdmin ? (
                <Link to="/admin" className="btn-secondary">
                  Mở trang Quản trị model
                </Link>
              ) : undefined
            }
          >
            <p>
              Hiện hệ thống có <strong className="num text-ink">{usable.length}</strong> model sẵn sàng{usable[0] ? <> (<span className="num">{usable[0].id}</span>)</> : null}. So sánh đa kiến trúc chạy cùng một ảnh qua từ 2 đến 4 model khác nhau.
            </p>
            <p className="mt-2">Các model thí nghiệm sẽ tự xuất hiện ở đây khi huấn luyện xong và được đưa vào registry{isAdmin ? "; bạn cũng có thể bật lại model đang tắt ở trang Quản trị." : "."}</p>
          </EmptyState>
        </Card>
      ) : (
        <>
          <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <Card className="animate-fade-up">
              <CardHeader
                title="Chọn model"
                subtitle={`Chọn từ ${MIN_MODELS} đến ${MAX_MODELS} model khác nhau.`}
                actions={
                  <Badge tone={countOk ? "blue" : "amber"}>
                    Đã chọn {selected.length}/{MAX_MODELS}
                  </Badge>
                }
              />
              <fieldset className="card-pad" disabled={mutation.isPending}>
                <legend className="sr-only">Model tham gia so sánh</legend>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {usable.map((m) => (
                    <ModelCheckCard key={m.id} model={m} checked={selected.includes(m.id)} disabled={selected.length >= MAX_MODELS} onToggle={() => toggle(m.id)} />
                  ))}
                </div>
                {!countOk && <p className="mt-3 text-[12.5px] font-medium text-sign-amber-deep">Cần chọn ít nhất {MIN_MODELS} model.</p>}
              </fieldset>
            </Card>

            <Card className="animate-fade-up" style={{ animationDelay: "60ms" }}>
              <CardHeader title="Ảnh và ngưỡng" />
              <div className="card-pad space-y-4">
                <ImageDropzone
                  compact
                  file={file}
                  previewUrl={previewUrl}
                  disabled={mutation.isPending}
                  onFile={(f) => {
                    setFile(f);
                    setFileError(null);
                    mutation.reset();
                  }}
                  onError={setFileError}
                />
                {fileError && <Callout tone="error">{fileError}</Callout>}
                <div>
                  <p className="label">Ngưỡng tin cậy</p>
                  <Segmented
                    label="Cách đặt ngưỡng tin cậy"
                    value={confMode}
                    onChange={setConfMode}
                    options={[
                      { value: "own", label: "Ngưỡng vận hành của từng model" },
                      { value: "shared", label: "Cùng một ngưỡng" },
                    ]}
                  />
                  {confMode === "shared" ? (
                    <div className="mt-3">
                      <ConfSlider id="compare-conf" value={conf} onChange={(v) => setConf(clampConf(v))} disabled={mutation.isPending} label="Ngưỡng chung cho mọi model" />
                    </div>
                  ) : (
                    <p className="mt-2 text-[12px] text-ink-3">Mỗi model dùng ngưỡng vận hành riêng (điểm F1 tốt nhất trên tập validation của model đó).</p>
                  )}
                </div>
                <button type="button" className="btn-primary w-full !min-h-[46px] text-[15px]" disabled={!canRun} onClick={run} aria-busy={mutation.isPending}>
                  {mutation.isPending ? <Spinner label="" /> : <GitCompareArrows className="h-[18px] w-[18px]" aria-hidden="true" />}
                  {mutation.isPending ? `Đang chạy ${selected.length} model…` : `So sánh ${selected.length} model`}
                </button>
              </div>
            </Card>
          </div>

          <section className="mt-4 space-y-4" aria-label="Kết quả so sánh" aria-live="polite">
            {mutation.isPending ? (
              <Card>
                <LoadingBlock className="min-h-[220px]" label="Các model đang lần lượt xử lý ảnh… (model chưa nạp sẽ mất thêm vài giây)" />
              </Card>
            ) : mutation.isError ? (
              <Card>
                <ErrorState error={mutation.error} title="So sánh không thành công" onRetry={canRun ? run : undefined} />
              </Card>
            ) : result && resultUrl ? (
              <>
                {failures.length > 0 && (
                  <Callout tone="warn" title={`${fmtInt(failures.length)}/${fmtInt(panels.length)} model không chạy được`}>
                    Kết quả của các model còn lại vẫn được giữ. Bảng so sánh bên dưới chỉ gồm {fmtInt(runs.length)} model chạy thành công{runs.length < MIN_MODELS ? " — chưa đủ 2 model để đối chiếu, hãy thử lại hoặc chọn model khác" : ""}.
                  </Callout>
                )}
                <div className={clsx("grid gap-4", panels.length === 3 ? "lg:grid-cols-2 2xl:grid-cols-3" : "lg:grid-cols-2")} data-testid="compare-panels">
                  {panels.map((p, i) => {
                    if (!p.ok) {
                      return (
                        <Card key={p.id} className="flex animate-fade-up flex-col overflow-hidden border-sign-red/40" style={{ animationDelay: `${i * 60}ms` }} data-testid="compare-error-card">
                          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-paper-line px-3.5 py-2.5">
                            <div className="min-w-0">
                              <p className="truncate text-[13.5px] font-semibold text-ink">{modelName(p.id)}</p>
                              <p className="num truncate text-[11px] text-ink-3">{p.id}</p>
                            </div>
                            <Badge tone="red" icon={<AlertTriangle className="h-3 w-3" aria-hidden="true" />}>
                              Lỗi
                            </Badge>
                          </div>
                          <div role="alert" className="flex min-h-[200px] flex-1 flex-col items-center justify-center gap-2 bg-sign-red-soft/60 px-6 py-8 text-center">
                            <span className="flex h-11 w-11 items-center justify-center rounded-full bg-white text-sign-red ring-1 ring-sign-red/30" aria-hidden="true">
                              <AlertTriangle className="h-5 w-5" />
                            </span>
                            <p className="text-[14px] font-semibold text-ink">Model này không chạy được</p>
                            <p className="max-w-sm text-[13px] leading-relaxed text-ink-2">{p.error?.message ?? "Máy chủ không trả kết quả cho model này."}</p>
                            {p.error?.code && <p className="num text-[11px] text-ink-3">Mã lỗi: {p.error.code}</p>}
                          </div>
                        </Card>
                      );
                    }
                    const { run: r, boxes } = p.ok;
                    return (
                    <Card key={r.id} className="animate-fade-up overflow-hidden" style={{ animationDelay: `${i * 60}ms` }}>
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-paper-line px-3.5 py-2.5">
                        <div className="min-w-0">
                          <p className="truncate text-[13.5px] font-semibold text-ink">{modelName(r.model_id)}</p>
                          <p className="num truncate text-[11px] text-ink-3">{r.model_id}</p>
                        </div>
                        <div className="num flex items-center gap-3 text-[12.5px] text-ink-2">
                          <span>
                            <strong className="text-ink">{fmtInt(r.n_detections)}</strong> biển
                          </span>
                          <span>
                            <strong className="text-ink">{fmtMs(r.latency_ms)}</strong>
                          </span>
                        </div>
                      </div>
                      <div className="p-2">
                        <DetectionCanvas
                          src={resultUrl}
                          alt={`Kết quả của ${r.model_id} trên ảnh ${r.image_name}: ${r.n_detections} biển`}
                          imageW={r.image_w}
                          imageH={r.image_h}
                          boxes={boxes}
                          activeKey={activeCluster}
                          onActiveChange={(k) => setActiveCluster(typeof k === "number" ? k : null)}
                          maxHeightVh={56}
                        />
                      </div>
                    </Card>
                    );
                  })}
                </div>

                <Card>
                  <CardHeader title="Bảng so sánh" subtitle={`Cùng một ảnh (${runs[0]?.image_name ?? ""}) · hai hộp được coi là cùng một biển khi chồng nhau IoU ≥ ${fmtNum(MATCH_IOU, 1)}.`} />
                  <div className="table-wrap">
                    <table className="table">
                      <caption className="sr-only">So sánh kết quả giữa các model trên cùng một ảnh</caption>
                      <thead>
                        <tr>
                          <th scope="col">Chỉ số</th>
                          {runs.map((r) => (
                            <th key={r.id} scope="col" className="!normal-case !tracking-normal">
                              <span className="num text-[12px] text-ink">{r.model_id}</span>
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <th scope="row">Số biển phát hiện</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num font-semibold">{fmtInt(p.run.n_detections)}</td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row">Độ trễ suy luận</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num font-semibold">{fmtMs(p.run.latency_ms)}</td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row">Độ tin cậy trung bình</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num font-semibold">{fmtPct(p.avg, 1)}</td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row">Biển cần kiểm tra</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num font-semibold">{fmtInt(p.lowConf)}</td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row">Ngưỡng tin cậy dùng</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num">{fmtNum(p.run.conf, 2)}</td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row" className="align-top">
                            Thấy mà model khác không thấy
                            <span className="block text-[11px] font-normal text-ink-3">(hoặc model khác gán lớp khác)</span>
                          </th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="align-top">
                              {p.unique.length === 0 ? (
                                <span className="text-ink-3">Không có</span>
                              ) : (
                                <span className="flex flex-wrap gap-1">
                                  {p.unique.map((c) => {
                                    const it = c.byRun[runs.indexOf(p.run)]!;
                                    return (
                                      <button key={c.id} type="button" className="rounded-md" onMouseEnter={() => setActiveCluster(c.id)} onMouseLeave={() => setActiveCluster(null)} onFocus={() => setActiveCluster(c.id)} onBlur={() => setActiveCluster(null)} aria-label={`Biển ${it.class_code} – ${it.name_vi}, làm nổi bật trên ảnh`}>
                                        <SignPlate code={it.class_code} group={it.group} size="sm" />
                                      </button>
                                    );
                                  })}
                                </span>
                              )}
                            </td>
                          ))}
                        </tr>
                        <tr>
                          <th scope="row">Bỏ sót so với model khác</th>
                          {perRun.map((p) => (
                            <td key={p.run.id} className="num">{fmtInt(p.missed.length)}</td>
                          ))}
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </Card>

                <Card>
                  <CardHeader
                    title="Đối chiếu từng biển"
                    subtitle={clusters.length === 0 ? undefined : disagreeCount === 0 ? "Các model thống nhất trên mọi biển." : `${fmtInt(disagreeCount)}/${fmtInt(clusters.length)} biển có khác biệt giữa các model (tô nền vàng).`}
                  />
                  {clusters.length === 0 ? (
                    <EmptyState title="Không model nào phát hiện biển báo" compact>
                      Thử hạ ngưỡng tin cậy hoặc dùng ảnh khác.
                    </EmptyState>
                  ) : (
                    <div className="table-wrap">
                      <table className="table">
                        <caption className="sr-only">Mỗi dòng là một biển trên ảnh; mỗi cột là kết quả của một model</caption>
                        <thead>
                          <tr>
                            <th scope="col">Biển trên ảnh</th>
                            {runs.map((r) => (
                              <th key={r.id} scope="col" className="!normal-case !tracking-normal">
                                <span className="num text-[12px] text-ink">{r.model_id}</span>
                              </th>
                            ))}
                            <th scope="col">Nhận xét</th>
                          </tr>
                        </thead>
                        <tbody>
                          {clusters.map((c) => {
                            const ag = agreement(c);
                            return (
                              <tr key={c.id} onMouseEnter={() => setActiveCluster(c.id)} onMouseLeave={() => setActiveCluster(null)} className={clsx(ag !== "all" && "!bg-sign-amber-soft/70", activeCluster === c.id && "!bg-sign-blue-soft")}>
                                <th scope="row">
                                  <span className="flex items-center gap-2">
                                    <BoxCrop src={resultUrl} imageW={runs[0]!.image_w} imageH={runs[0]!.image_h} box={c.ref} size={36} label={`Vùng ảnh của biển số ${c.id + 1}`} />
                                    <span className="num text-[12px] text-ink-2">#{c.id + 1}</span>
                                  </span>
                                </th>
                                {c.byRun.map((it, ri) => (
                                  <td key={runs[ri]!.id}>
                                    {it ? (
                                      <span className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                                        <SignPlate code={it.class_code} group={it.group} size="sm" />
                                        <span className="num text-[12.5px] font-semibold">{fmtPct(it.score, 1)}</span>
                                      </span>
                                    ) : (
                                      <span className="inline-flex items-center gap-1 text-[12.5px] text-ink-3">
                                        <Minus className="h-3.5 w-3.5" aria-hidden="true" />
                                        Không thấy
                                      </span>
                                    )}
                                  </td>
                                ))}
                                <td>{ag === "all" ? <Badge tone="green">Thống nhất</Badge> : ag === "conflict" ? <Badge tone="red">Khác lớp</Badge> : <Badge tone="amber">Có model bỏ sót</Badge>}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </Card>
              </>
            ) : (
              <Card>
                <EmptyState title="Chưa có kết quả so sánh" icon={<GitCompareArrows className="h-5 w-5" />}>
                  Chọn model và một ảnh rồi bấm <strong>So sánh</strong>. Mỗi model tạo một lượt trong lịch sử (loại “So sánh”).
                </EmptyState>
              </Card>
            )}
          </section>
        </>
      )}
    </>
  );
}
