/** 06 · Lịch sử — phân trang + lọc ở server (GET /history), chi tiết, phản hồi, xoá, xuất CSV theo đúng bộ lọc. */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Download, Eye, FilterX, History as HistoryIcon, ScanSearch, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { KIND_LABEL, ReviewBadge, RunMeta, RunViewer } from "@/components/detection/RunViewer";
import { SignPlate } from "@/components/signs";
import { useToast } from "@/components/Toast";
import { Badge, Callout, Card, ConfirmDialog, EmptyState, ErrorState, Modal, PageHeader, Pagination, Segmented, Skeleton, Spinner } from "@/components/ui";
import { errorMessage, historyImageUrl } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { HistoryQuery, ReviewStatus, Run, RunKind } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtDateTime, fmtInt, fmtMs, localDayToUtcParam } from "@/lib/format";
import { useCatalog, useDocumentTitle, useModels } from "@/lib/hooks";

const PAGE_SIZE = 12;
const KINDS: RunKind[] = ["image", "compare", "snapshot"];
const REVIEWS: { value: ReviewStatus; label: string }[] = [
  { value: "auto", label: "Tự chấp nhận" },
  { value: "needs_review", label: "Cần kiểm tra" },
  { value: "reviewed", label: "Đã duyệt" },
];

interface Filters {
  model_id: string;
  kind: RunKind | "";
  review_status: ReviewStatus | "";
  class_id: number | null;
  from: string;
  to: string;
  mine: boolean;
}

function readFilters(p: URLSearchParams): Filters {
  const kind = p.get("kind") ?? "";
  const review = p.get("review_status") ?? "";
  const cls = p.get("class_id");
  const day = (v: string | null) => (v && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : "");
  return {
    model_id: p.get("model_id") ?? "",
    kind: (KINDS as string[]).includes(kind) ? (kind as RunKind) : "",
    review_status: REVIEWS.some((r) => r.value === review) ? (review as ReviewStatus) : "",
    class_id: cls !== null && /^\d+$/.test(cls) ? Number(cls) : null,
    from: day(p.get("from")),
    to: day(p.get("to")),
    mine: p.get("mine") === "1",
  };
}

function toApiFilters(f: Filters): Omit<HistoryQuery, "page" | "page_size"> {
  return {
    model_id: f.model_id || undefined,
    kind: f.kind || undefined,
    review_status: f.review_status || undefined,
    class_id: f.class_id,
    date_from: f.from ? localDayToUtcParam(f.from) : undefined,
    date_to: f.to ? localDayToUtcParam(f.to) : undefined,
    mine: f.mine || undefined,
  };
}

function Thumb({ run, size = 56 }: { run: Run; size?: number }) {
  const [failed, setFailed] = useState(false);
  return (
    <span className="relative block shrink-0 overflow-hidden rounded-md border border-paper-line bg-asphalt-900" style={{ width: Math.round(size * 1.5), height: size }}>
      {failed ? (
        <span className="flex h-full w-full items-center justify-center text-[10px] text-asphalt-300">Mất ảnh</span>
      ) : (
        <img src={historyImageUrl(run.id)} alt={`Ảnh thu nhỏ của lượt #${run.id} (${run.image_name})`} loading="lazy" decoding="async" className="h-full w-full object-cover" onError={() => setFailed(true)} />
      )}
    </span>
  );
}

function SignsPreview({ run }: { run: Run }) {
  if (run.items.length === 0) return <span className="text-[12px] text-ink-3">Không có biển</span>;
  const uniq = [...new Map(run.items.map((it) => [it.class_code, it])).values()];
  return (
    <span className="flex flex-wrap items-center gap-1">
      {uniq.slice(0, 3).map((it) => (
        <SignPlate key={it.class_code} code={it.class_code} group={it.group} size="sm" />
      ))}
      {uniq.length > 3 && <span className="num text-[11.5px] text-ink-3">+{uniq.length - 3}</span>}
    </span>
  );
}

function RunDetailModal({ runId, seed, onClose, onDelete }: { runId: number; seed?: Run; onClose: () => void; onDelete: (run: Run) => void }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: qk.run(runId), queryFn: ({ signal }) => api.run(runId, signal), initialData: seed, staleTime: 0 });
  const run = q.data;
  return (
    <Modal open onClose={onClose} size="xl" title={run ? `Lượt #${run.id} · ${run.image_name}` : `Lượt #${runId}`} description={run ? `${KIND_LABEL[run.kind] ?? run.kind} · ${fmtDateTime(run.created_at)}${run.username ? ` · @${run.username}` : ""}` : undefined}
      footer={
        run ? (
          <>
            <button type="button" className="btn-ghost btn-sm mr-auto !text-sign-red-deep hover:!bg-sign-red-soft" onClick={() => onDelete(run)}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              Xoá lượt này
            </button>
            <button type="button" className="btn-secondary" onClick={onClose} data-autofocus>
              Đóng
            </button>
          </>
        ) : undefined
      }
    >
      <div className="p-4 sm:p-5" data-testid="run-detail">
        {!run && q.isPending ? (
          <div className="space-y-3" role="status" aria-label="Đang tải chi tiết lượt nhận diện">
            <Skeleton className="h-6 w-2/3" />
            <Skeleton className="h-[320px]" />
          </div>
        ) : !run ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title="Không tải được lượt nhận diện" />
        ) : (
          <div className="space-y-4">
            <RunMeta run={run} />
            {q.isError && <Callout tone="warn">Không làm mới được dữ liệu: {errorMessage(q.error)}. Đang hiển thị bản đã tải trước đó.</Callout>}
            <RunViewer run={run} imageSrc={historyImageUrl(run.id)} onRunChange={(next) => qc.setQueryData(qk.run(next.id), next)} />
          </div>
        )}
      </div>
    </Modal>
  );
}

export default function HistoryPage() {
  useDocumentTitle("Lịch sử");
  const { isAdmin } = useAuth();
  const toast = useToast();
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const rawFilters = useMemo(() => readFilters(params), [params]);
  // phạm vi "của tôi" chỉ có nghĩa với quản trị viên; người dùng thường luôn chỉ thấy lượt của mình
  const filters = useMemo(() => (isAdmin ? rawFilters : { ...rawFilters, mine: false }), [rawFilters, isAdmin]);
  const page = Math.max(1, Number(params.get("page")) || 1);
  const openId = params.get("run") && /^\d+$/.test(params.get("run")!) ? Number(params.get("run")) : null;
  const [toDelete, setToDelete] = useState<Run | null>(null);

  const query: HistoryQuery = useMemo(() => ({ page, page_size: PAGE_SIZE, ...toApiFilters(filters) }), [page, filters]);
  const list = useQuery({ queryKey: qk.history(query), queryFn: ({ signal }) => api.history(query, signal), placeholderData: keepPreviousData });
  const models = useModels();
  const catalog = useCatalog();

  const setParam = (patch: Record<string, string | null>, resetPage = true) => {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(patch)) {
      if (v) next.set(k, v);
      else next.delete(k);
    }
    if (resetPage) next.delete("page");
    setParams(next, { replace: true });
  };

  const active = !!(filters.model_id || filters.kind || filters.review_status || filters.class_id !== null || filters.from || filters.to);
  const dateError = filters.from && filters.to && filters.from > filters.to ? "Ngày bắt đầu đang sau ngày kết thúc." : null;

  const del = useMutation({
    mutationFn: (run: Run) => api.deleteRun(run.id),
    onSuccess: (_d, run) => {
      toast.success(`Đã xoá lượt #${run.id}.`);
      setToDelete(null);
      qc.removeQueries({ queryKey: qk.run(run.id) });
      const lastOnPage = (list.data?.items.length ?? 0) <= 1 && page > 1;
      const next = new URLSearchParams(params);
      next.delete("run");
      if (lastOnPage) next.set("page", String(page - 1));
      setParams(next, { replace: true });
      void qc.invalidateQueries({ queryKey: qk.historyAll });
      void qc.invalidateQueries({ queryKey: qk.statsAll });
    },
  });

  const exportCsv = useMutation({
    mutationFn: () => api.exportCsv(toApiFilters(filters)),
    onSuccess: ({ blob, filename }) => {
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename ?? "vntsr_history.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 2000);
      toast.success("Đã xuất CSV theo bộ lọc hiện tại.");
    },
    onError: (e) => toast.error(`Không xuất được CSV: ${errorMessage(e)}`),
  });

  const modelOptions = useMemo(() => {
    const ids = new Set((models.data?.items ?? []).map((m) => m.id));
    if (filters.model_id) ids.add(filters.model_id);
    return [...ids];
  }, [models.data, filters.model_id]);

  const items = list.data?.items ?? [];
  const total = list.data?.total ?? 0;
  const seed = openId !== null ? items.find((r) => r.id === openId) : undefined;
  const openRun = (id: number) => setParam({ run: String(id) }, false);

  return (
    <>
      <PageHeader
        marker="06"
        title="Lịch sử nhận diện"
        description={isAdmin ? (filters.mine ? "Các lượt nhận diện của riêng bạn." : "Toàn bộ lượt nhận diện của mọi người dùng trong hệ thống (quyền quản trị).") : "Các lượt nhận diện của bạn: ảnh tải lên, lượt so sánh và khung hình đã lưu."}
        actions={
          <>
            {isAdmin && (
              <Segmented
                label="Phạm vi dữ liệu"
                size="sm"
                value={filters.mine ? "mine" : "all"}
                onChange={(v) => setParam({ mine: v === "mine" ? "1" : null })}
                options={[{ value: "all", label: "Toàn hệ thống" }, { value: "mine", label: "Của tôi" }]}
              />
            )}
          <button type="button" className="btn-secondary" onClick={() => exportCsv.mutate()} disabled={exportCsv.isPending || total === 0} aria-busy={exportCsv.isPending} title={total === 0 ? "Không có dữ liệu để xuất" : "Xuất mọi lượt khớp bộ lọc hiện tại"}>
            {exportCsv.isPending ? <Spinner label="" /> : <Download className="h-4 w-4" aria-hidden="true" />}
            Xuất CSV
          </button>
          </>
        }
      />

      <Card className="mb-4">
        <form className="grid gap-3 p-3 sm:grid-cols-2 sm:p-4 lg:grid-cols-3 2xl:grid-cols-6" onSubmit={(e) => e.preventDefault()} aria-label="Bộ lọc lịch sử">
          <div>
            <label htmlFor="h-model" className="label">Model</label>
            <select id="h-model" className="input" value={filters.model_id} onChange={(e) => setParam({ model_id: e.target.value || null })}>
              <option value="">Tất cả model</option>
              {modelOptions.map((id) => (
                <option key={id} value={id}>{id}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="h-kind" className="label">Loại lượt</label>
            <select id="h-kind" className="input" value={filters.kind} onChange={(e) => setParam({ kind: e.target.value || null })}>
              <option value="">Tất cả loại</option>
              {KINDS.map((k) => (
                <option key={k} value={k}>{KIND_LABEL[k]}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="h-review" className="label">Trạng thái duyệt</label>
            <select id="h-review" className="input" value={filters.review_status} onChange={(e) => setParam({ review_status: e.target.value || null })}>
              <option value="">Tất cả trạng thái</option>
              {REVIEWS.map((r) => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="h-class" className="label">Có lớp biển</label>
            <select id="h-class" className="input" value={filters.class_id ?? ""} onChange={(e) => setParam({ class_id: e.target.value || null })} disabled={catalog.isPending}>
              <option value="">{catalog.isError ? "Không tải được danh mục" : "Bất kỳ lớp nào"}</option>
              {(catalog.data?.items ?? []).map((s) => (
                <option key={s.id} value={s.id}>{s.code} – {s.name_vi}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="h-from" className="label">Từ ngày</label>
            <input id="h-from" type="date" className={clsx("input", dateError && "input-invalid")} value={filters.from} max={filters.to || undefined} onChange={(e) => setParam({ from: e.target.value || null })} aria-invalid={!!dateError} />
          </div>
          <div>
            <label htmlFor="h-to" className="label">Đến ngày</label>
            <input id="h-to" type="date" className={clsx("input", dateError && "input-invalid")} value={filters.to} min={filters.from || undefined} onChange={(e) => setParam({ to: e.target.value || null })} aria-invalid={!!dateError} />
          </div>
        </form>
        {(active || dateError) && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-paper-line px-3 py-2.5 sm:px-4">
            <p className={clsx("text-[12.5px]", dateError ? "font-medium text-sign-red-deep" : "text-ink-3")} role={dateError ? "alert" : undefined}>
              {dateError ?? "Đang áp dụng bộ lọc — CSV xuất ra cũng theo bộ lọc này."}
            </p>
            <button type="button" className="btn-ghost btn-sm" onClick={() => setParams(new URLSearchParams(filters.mine ? { mine: "1" } : {}), { replace: true })}>
              <FilterX className="h-4 w-4" aria-hidden="true" />
              Xoá bộ lọc
            </button>
          </div>
        )}
      </Card>

      <Card>
        {list.isPending ? (
          <div className="space-y-2.5 p-4" role="status" aria-label="Đang tải lịch sử">
            {Array.from({ length: 6 }, (_, i) => (
              <Skeleton key={i} className="h-[60px]" />
            ))}
          </div>
        ) : list.isError ? (
          <ErrorState error={list.error} onRetry={() => void list.refetch()} title="Không tải được lịch sử" />
        ) : items.length === 0 ? (
          <EmptyState
            title={active ? "Không có lượt nào khớp bộ lọc" : "Chưa có lượt nhận diện nào"}
            icon={<HistoryIcon className="h-5 w-5" />}
            action={
              active ? (
                <button type="button" className="btn-secondary" onClick={() => setParams(new URLSearchParams(filters.mine ? { mine: "1" } : {}), { replace: true })}>
                  Xoá bộ lọc
                </button>
              ) : (
                <Link to="/detect" className="btn-primary">
                  <ScanSearch className="h-4 w-4" aria-hidden="true" />
                  Nhận diện ảnh đầu tiên
                </Link>
              )
            }
          >
            {active ? "Thử nới khoảng ngày hoặc bỏ bớt điều kiện lọc." : "Mỗi lần nhận diện ảnh, so sánh model hoặc lưu khung hình sẽ tạo một lượt ở đây."}
          </EmptyState>
        ) : (
          <div className={clsx("transition-opacity", list.isPlaceholderData && "opacity-60")}>
            {/* bảng (màn vừa trở lên) */}
            <div className="table-wrap hidden md:block">
              <table className="table" data-testid="history-table">
                <caption className="sr-only">Danh sách lượt nhận diện, mới nhất ở trên</caption>
                <thead>
                  <tr>
                    <th scope="col">Lượt</th>
                    <th scope="col">Thời gian</th>
                    {isAdmin && <th scope="col">Người dùng</th>}
                    <th scope="col">Model</th>
                    <th scope="col">Loại</th>
                    <th scope="col">Biển phát hiện</th>
                    <th scope="col" className="text-right">Độ trễ</th>
                    <th scope="col">Duyệt</th>
                    <th scope="col" className="text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((r) => (
                    <tr key={r.id} data-testid="history-row">
                      <th scope="row">
                        <button type="button" className="flex items-center gap-3 text-left" onClick={() => openRun(r.id)} aria-label={`Xem chi tiết lượt #${r.id} (${r.image_name})`}>
                          <Thumb run={r} size={44} />
                          <span className="min-w-0">
                            <span className="num block text-[12.5px] font-semibold text-ink">#{r.id}</span>
                            <span className="block max-w-[180px] truncate text-[12px] font-normal text-ink-3" title={r.image_name}>{r.image_name}</span>
                          </span>
                        </button>
                      </th>
                      <td className="num whitespace-nowrap text-[12.5px]">{fmtDateTime(r.created_at)}</td>
                      {isAdmin && <td className="num text-[12.5px]">{r.username ? `@${r.username}` : "—"}</td>}
                      <td className="num max-w-[190px] truncate text-[12px]" title={r.model_version}>{r.model_id}</td>
                      <td>
                        <Badge tone="neutral">{KIND_LABEL[r.kind] ?? r.kind}</Badge>
                      </td>
                      <td>
                        <span className="flex items-center gap-2">
                          <span className="num w-5 text-right text-[13px] font-semibold text-ink">{fmtInt(r.n_detections)}</span>
                          <SignsPreview run={r} />
                        </span>
                      </td>
                      <td className="num whitespace-nowrap text-right text-[12.5px]">{fmtMs(r.latency_ms)}</td>
                      <td>
                        <ReviewBadge status={r.review_status} />
                      </td>
                      <td>
                        <span className="flex justify-end gap-1">
                          <button type="button" className="btn-ghost btn-sm !px-2" onClick={() => openRun(r.id)} aria-label={`Xem lượt #${r.id}`}>
                            <Eye className="h-4 w-4" aria-hidden="true" />
                            Xem
                          </button>
                          <button type="button" className="btn-ghost btn-sm !px-2 !text-sign-red-deep hover:!bg-sign-red-soft" onClick={() => setToDelete(r)} aria-label={`Xoá lượt #${r.id}`}>
                            <Trash2 className="h-4 w-4" aria-hidden="true" />
                          </button>
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* thẻ (màn nhỏ) */}
            <ul className="divide-y divide-paper-line md:hidden" aria-label="Danh sách lượt nhận diện">
              {items.map((r) => (
                <li key={r.id} className="flex gap-3 p-3">
                  <button type="button" onClick={() => openRun(r.id)} aria-label={`Xem chi tiết lượt #${r.id}`} className="shrink-0 self-start">
                    <Thumb run={r} size={56} />
                  </button>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                      <span className="num text-[13px] font-semibold text-ink">#{r.id}</span>
                      <Badge tone="neutral">{KIND_LABEL[r.kind] ?? r.kind}</Badge>
                      <ReviewBadge status={r.review_status} />
                    </div>
                    <p className="num mt-1 truncate text-[12px] text-ink-3">
                      {fmtDateTime(r.created_at)}
                      {isAdmin && r.username ? ` · @${r.username}` : ""}
                    </p>
                    <p className="num truncate text-[12px] text-ink-3">{r.model_id} · {fmtMs(r.latency_ms)}</p>
                    <div className="mt-1.5 flex items-center gap-2">
                      <span className="num text-[13px] font-semibold text-ink">{fmtInt(r.n_detections)}</span>
                      <SignsPreview run={r} />
                    </div>
                    <div className="mt-2 flex gap-2">
                      <button type="button" className="btn-secondary btn-sm" onClick={() => openRun(r.id)}>
                        <Eye className="h-4 w-4" aria-hidden="true" />
                        Xem
                      </button>
                      <button type="button" className="btn-secondary btn-sm !text-sign-red-deep" onClick={() => setToDelete(r)} aria-label={`Xoá lượt #${r.id}`}>
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                        Xoá
                      </button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>

            <div className="border-t border-paper-line">
              <Pagination page={page} pageSize={PAGE_SIZE} total={total} busy={list.isFetching} onPage={(p) => setParam({ page: p > 1 ? String(p) : null }, false)} />
            </div>
          </div>
        )}
      </Card>

      {openId !== null && (
        <RunDetailModal key={openId} runId={openId} seed={seed} onClose={() => setParam({ run: null }, false)} onDelete={(r) => {
            // đóng hộp chi tiết trước khi mở hộp xác nhận (tránh hai hộp thoại chồng nhau)
            setParam({ run: null }, false);
            setToDelete(r);
          }}
        />
      )}

      <ConfirmDialog
        open={!!toDelete}
        title={toDelete ? `Xoá lượt #${toDelete.id}?` : ""}
        danger
        confirmLabel="Xoá vĩnh viễn"
        busy={del.isPending}
        error={del.error}
        onCancel={() => {
          setToDelete(null);
          del.reset();
        }}
        onConfirm={() => toDelete && del.mutate(toDelete)}
      >
        {toDelete && (
          <p>
            Lượt nhận diện trên ảnh <strong className="text-ink">{toDelete.image_name}</strong> cùng {fmtInt(toDelete.n_detections)} biển và các phản hồi sẽ bị xoá khỏi lịch sử{toDelete.kind === "compare" ? " (ảnh gốc được giữ lại nếu các lượt so sánh khác còn dùng)" : ", kể cả ảnh gốc"}. Không thể hoàn tác.
          </p>
        )}
      </ConfirmDialog>
    </>
  );
}
