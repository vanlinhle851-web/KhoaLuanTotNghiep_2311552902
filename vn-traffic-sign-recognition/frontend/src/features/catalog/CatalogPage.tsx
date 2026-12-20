/** 05 · Danh mục biển báo — công khai. Tìm kiếm + lọc nhóm ở server (GET /signs?q=&group=); chi tiết kèm số mẫu khi đã đăng nhập. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { Search, SearchX, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { GroupBadge, GroupGlyph, SignPlate } from "@/components/signs";
import { Card, EmptyState, ErrorState, Modal, PageHeader, Skeleton } from "@/components/ui";
import { api, qk } from "@/lib/api/endpoints";
import type { Sign } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtInt } from "@/lib/format";
import { useCatalog, useDebounced, useDocumentTitle, useGroupMeta } from "@/lib/hooks";

function SignImage({ sign, className }: { sign: Sign; className?: string }) {
  const meta = useGroupMeta();
  const [failed, setFailed] = useState(false);
  if (failed) {
    return (
      <span className={clsx("flex items-center justify-center bg-paper-soft", className)} role="img" aria-label={`Chưa có ảnh minh hoạ cho biển ${sign.code}`}>
        <GroupGlyph group={sign.group} color={meta.color(sign.group)} size={40} />
      </span>
    );
  }
  return <img src={`/reports/signs/${sign.id}.jpg`} alt={`Ảnh minh hoạ biển ${sign.code} – ${sign.name_vi}`} loading="lazy" decoding="async" className={clsx("object-cover", className)} onError={() => setFailed(true)} />;
}

function SignDetail({ sign, onClose }: { sign: Sign; onClose: () => void }) {
  const { status } = useAuth();
  const authed = status === "authed";
  const dataset = useQuery({ queryKey: qk.dataset, queryFn: ({ signal }) => api.dataset(signal), enabled: authed, staleTime: 5 * 60_000 });
  const stats = dataset.data?.classes?.find((c) => c.id === sign.id) ?? null;

  return (
    <Modal open onClose={onClose} title={`${sign.code} · ${sign.name_vi}`} size="lg">
      <div className="grid gap-5 p-4 sm:grid-cols-[220px_minmax(0,1fr)] sm:p-5" data-testid="sign-detail">
        <SignImage sign={sign} className="aspect-square w-full max-w-[260px] rounded-xl border border-paper-line sm:max-w-none" />
        <div className="min-w-0 space-y-3.5">
          <div className="flex flex-wrap items-center gap-2">
            <SignPlate code={sign.code} group={sign.group} size="lg" />
            <GroupBadge group={sign.group} name={sign.group_name} />
          </div>
          <dl className="space-y-3 text-[13.5px]">
            <div>
              <dt className="eyebrow">Tên tiếng Việt</dt>
              <dd className="mt-0.5 text-[16px] font-semibold text-ink">{sign.name_vi}</dd>
            </div>
            <div>
              <dt className="eyebrow">Tên tiếng Anh</dt>
              <dd className="mt-0.5 text-ink-2">{sign.name_en || "—"}</dd>
            </div>
            <div>
              <dt className="eyebrow">Ý nghĩa</dt>
              <dd className="mt-0.5 leading-relaxed text-ink-2">{sign.description || "Chưa có mô tả."}</dd>
            </div>
            <div className="flex flex-wrap gap-x-8 gap-y-2">
              <div>
                <dt className="eyebrow">Mã lớp (ID)</dt>
                <dd className="num mt-0.5 font-semibold text-ink">{sign.id}</dd>
              </div>
              {sign.raw && sign.raw !== sign.code && (
                <div>
                  <dt className="eyebrow">Nhãn gốc trong dữ liệu</dt>
                  <dd className="num mt-0.5 text-ink-2">{sign.raw}</dd>
                </div>
              )}
            </div>
          </dl>

          <div className="rounded-lg border border-paper-line bg-paper-soft p-3.5">
            <p className="eyebrow mb-2">Số mẫu trong bộ dữ liệu</p>
            {!authed ? (
              <p className="text-[13px] text-ink-2">
                <Link to="/login" state={{ from: `/catalog?sign=${sign.id}` }} className="font-semibold text-sign-blue-deep underline-offset-2 hover:underline">
                  Đăng nhập
                </Link>{" "}
                để xem số hộp của lớp này trong các tập train / validation / test.
              </p>
            ) : dataset.isPending ? (
              <div className="grid grid-cols-4 gap-3" role="status" aria-label="Đang tải số mẫu">
                {[0, 1, 2, 3].map((i) => (
                  <Skeleton key={i} className="h-10" />
                ))}
              </div>
            ) : dataset.isError ? (
              <p className="text-[13px] text-ink-2">
                Không tải được thống kê dữ liệu.{" "}
                <button type="button" className="font-semibold text-sign-blue-deep underline-offset-2 hover:underline" onClick={() => void dataset.refetch()}>
                  Thử lại
                </button>
              </p>
            ) : !stats ? (
              <p className="text-[13px] text-ink-2">Báo cáo dữ liệu chưa có thống kê cho lớp này.</p>
            ) : (
              <dl className="grid grid-cols-4 gap-3 text-center">
                {(
                  [
                    ["Tổng", stats.boxes],
                    ["Train", stats.train],
                    ["Validation", stats.val],
                    ["Test", stats.test],
                  ] as const
                ).map(([k, n]) => (
                  <div key={k} className="rounded-md bg-white px-1 py-1.5 ring-1 ring-paper-line">
                    <dt className="text-[11px] text-ink-3">{k}</dt>
                    <dd className={clsx("num text-[16px] font-semibold", n === 0 ? "text-ink-4" : "text-ink")}>{fmtInt(n)}</dd>
                  </div>
                ))}
              </dl>
            )}
            {stats && (stats.val === 0 || stats.test === 0) && <p className="mt-2 text-[12px] text-ink-3">Lớp hiếm: không có mẫu ở {[stats.val === 0 ? "validation" : null, stats.test === 0 ? "test" : null].filter(Boolean).join(" và ")} nên không tính được AP trên tập đó.</p>}
          </div>
        </div>
      </div>
    </Modal>
  );
}

export default function CatalogPage() {
  useDocumentTitle("Danh mục biển báo");
  const [params, setParams] = useSearchParams();
  const group = params.get("group") ?? "";
  const [text, setText] = useState(params.get("q") ?? "");
  const q = useDebounced(text.trim(), 250);
  const signParam = params.get("sign");

  const all = useCatalog(); // danh sách đầy đủ: nhóm, số lượng, tra chi tiết theo id
  const list = useQuery({ queryKey: qk.signs(q, group), queryFn: ({ signal }) => api.signs(q, group, signal), placeholderData: keepPreviousData, staleTime: 5 * 60_000 });

  // giữ từ khoá trên URL để chia sẻ / tải lại trang
  useEffect(() => {
    if ((params.get("q") ?? "") === q) return;
    const next = new URLSearchParams(params);
    if (q) next.set("q", q);
    else next.delete("q");
    setParams(next, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const update = (key: string, value: string | null) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: key !== "sign" });
  };

  const groups = list.data?.groups ?? all.data?.groups ?? [];
  const totalAll = groups.reduce((s, g) => s + g.count, 0);
  const items = list.data?.items ?? [];
  const selected = signParam !== null && /^\d+$/.test(signParam) ? all.data?.items.find((s) => s.id === Number(signParam)) : undefined;
  const filtered = !!q || !!group;

  return (
    <>
      <PageHeader
        marker="05"
        title="Danh mục biển báo"
        description={`Các lớp biển báo giao thông Việt Nam mà hệ thống nhận diện được${totalAll ? ` (${totalAll} lớp, ${groups.length} nhóm)` : ""}. Ảnh minh hoạ lấy từ chính bộ dữ liệu huấn luyện.`}
      />

      <Card className="mb-4">
        <div className="flex flex-col gap-3 p-3 sm:p-4">
          <div className="relative max-w-xl">
            <label htmlFor="catalog-q" className="sr-only">
              Tìm theo mã hoặc tên biển
            </label>
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-4" aria-hidden="true" />
            <input id="catalog-q" type="search" className="input pl-9 pr-9" placeholder="Tìm theo mã (P.102) hoặc tên Việt / Anh…" value={text} onChange={(e) => setText(e.target.value)} autoComplete="off" />
            {text && (
              <button type="button" onClick={() => setText("")} aria-label="Xoá từ khoá" className="absolute right-1.5 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-md text-ink-3 hover:bg-paper-deep hover:text-ink">
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
          </div>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Lọc theo nhóm biển">
            <button type="button" aria-pressed={group === ""} onClick={() => update("group", null)} className={clsx("inline-flex min-h-[34px] items-center gap-1.5 rounded-full border px-3 text-[12.5px] font-medium transition-colors", group === "" ? "border-asphalt-800 bg-asphalt-800 text-white" : "border-paper-line bg-white text-ink-2 hover:border-asphalt-300")}>
              Tất cả
              {totalAll > 0 && <span className="num opacity-70">{totalAll}</span>}
            </button>
            {groups.map((g) => (
              <button key={g.group} type="button" aria-pressed={group === g.group} onClick={() => update("group", group === g.group ? null : g.group)} className={clsx("inline-flex min-h-[34px] items-center gap-1.5 rounded-full border px-3 text-[12.5px] font-medium transition-colors", group === g.group ? "border-asphalt-800 bg-asphalt-800 text-white" : "border-paper-line bg-white text-ink-2 hover:border-asphalt-300")}>
                <GroupGlyph group={g.group} color={g.color} />
                {g.group_name}
                <span className="num opacity-70">{g.count}</span>
              </button>
            ))}
          </div>
        </div>
      </Card>

      {list.isPending ? (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-6" role="status" aria-label="Đang tải danh mục">
          {Array.from({ length: 12 }, (_, i) => (
            <Skeleton key={i} className="aspect-[4/5] !rounded-plate" />
          ))}
        </div>
      ) : list.isError ? (
        <Card>
          <ErrorState error={list.error} onRetry={() => void list.refetch()} title="Không tải được danh mục biển báo" />
        </Card>
      ) : items.length === 0 ? (
        <Card>
          <EmptyState
            title="Không tìm thấy biển báo phù hợp"
            icon={<SearchX className="h-5 w-5" />}
            action={
              filtered ? (
                <button type="button" className="btn-secondary" onClick={() => { setText(""); setParams(new URLSearchParams(), { replace: true }); }}>
                  Xoá bộ lọc
                </button>
              ) : undefined
            }
          >
            {filtered ? "Thử từ khoá khác (mã biển như “W.224”, hoặc một phần tên) hay bỏ lọc nhóm." : "Danh mục đang trống."}
          </EmptyState>
        </Card>
      ) : (
        <>
          <p className="mb-2.5 text-[12.5px] text-ink-3" aria-live="polite" data-testid="catalog-count">
            {filtered ? (
              <>
                Tìm thấy <span className="num font-semibold text-ink">{fmtInt(list.data.total)}</span> / {fmtInt(totalAll)} biển
              </>
            ) : (
              <>
                Hiển thị toàn bộ <span className="num font-semibold text-ink">{fmtInt(list.data.total)}</span> biển
              </>
            )}
          </p>
          <ul className={clsx("grid grid-cols-2 gap-3 transition-opacity sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-6", list.isPlaceholderData && "opacity-60")} data-testid="catalog-grid">
            {items.map((s, i) => (
              <li key={s.id} className="animate-fade-up" style={{ animationDelay: `${Math.min(i, 18) * 18}ms` }}>
                <button type="button" onClick={() => update("sign", String(s.id))} data-testid="sign-card" className="group flex h-full w-full flex-col overflow-hidden rounded-plate border border-paper-line bg-white text-left shadow-plate transition-all hover:-translate-y-0.5 hover:border-asphalt-300 hover:shadow-lift">
                  <span className="relative block aspect-square overflow-hidden bg-paper-soft">
                    <SignImage sign={s} className="h-full w-full transition-transform duration-300 group-hover:scale-105" />
                  </span>
                  <span className="flex flex-1 flex-col gap-1.5 border-t border-paper-line p-2.5">
                    <SignPlate code={s.code} group={s.group} size="sm" className="self-start" />
                    <span className="line-clamp-2 text-[12.5px] font-medium leading-snug text-ink">{s.name_vi}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}

      {selected && <SignDetail sign={selected} onClose={() => update("sign", null)} />}
    </>
  );
}
