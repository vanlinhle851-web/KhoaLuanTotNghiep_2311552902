/**
 * 08 · Quản trị (chỉ admin; server vẫn kiểm tra quyền ở mọi endpoint /admin/*).
 * Model: bật/tắt, đặt mặc định (PATCH /admin/models/{id}) — hiển thị lỗi nghiệp vụ như CANNOT_DISABLE_DEFAULT.
 * Người dùng: danh sách phân trang + tìm kiếm ở server, đổi vai trò, khoá/mở (/admin/users).
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Boxes, Lock, LockOpen, Search, Star, Users, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ModelFlags, modelLatency } from "@/components/detection/controls";
import { useToast } from "@/components/Toast";
import { Badge, Callout, Card, CardHeader, ConfirmDialog, EmptyState, ErrorState, PageHeader, Pagination, Segmented, Skeleton, Spinner, Switch } from "@/components/ui";
import { errorMessage, isApiError } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { ModelInfo, Role, User } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtDate, fmtInt, fmtMap, fmtMb, fmtMs, fmtNum } from "@/lib/format";
import { useDebounced, useDocumentTitle, useModels } from "@/lib/hooks";

// ---- Model -----------------------------------------------------------------------------------

function ModelsPanel() {
  const toast = useToast();
  const qc = useQueryClient();
  const models = useModels();
  const [lastError, setLastError] = useState<{ id: string; message: string; code: string | null } | null>(null);

  const patch = useMutation({
    mutationFn: (v: { id: string; body: { enabled?: boolean; is_default?: boolean }; label: string }) => api.patchModel(v.id, v.body),
    onMutate: () => setLastError(null),
    onSuccess: (_m, v) => {
      toast.success(v.label);
      void qc.invalidateQueries({ queryKey: qk.models });
      void qc.invalidateQueries({ queryKey: ["health"] });
    },
    onError: (e, v) => {
      setLastError({ id: v.id, message: errorMessage(e), code: isApiError(e) ? e.code : null });
      void qc.invalidateQueries({ queryKey: qk.models }); // trạng thái thật luôn lấy lại từ server
    },
  });
  const busyId = patch.isPending ? patch.variables?.id : null;
  const items = models.data?.items ?? [];

  return (
    <Card>
      <CardHeader
        title="Model nhận diện"
        subtitle="Model đang bật mới xuất hiện ở các trang nhận diện. Hệ thống luôn có đúng một model mặc định và không thể tắt model đó."
        actions={items.length > 0 ? <Badge tone="neutral">{fmtInt(items.filter((m) => m.enabled).length)}/{fmtInt(items.length)} đang bật</Badge> : undefined}
      />
      {lastError && (
        <div className="px-4 pt-3 sm:px-5">
          <Callout tone="error" title="Không cập nhật được model" action={<button type="button" className="btn-ghost btn-sm !px-1.5" onClick={() => setLastError(null)} aria-label="Đóng thông báo lỗi"><X className="h-4 w-4" aria-hidden="true" /></button>}>
            {lastError.message}
            <span className="num mt-0.5 block text-[11.5px] text-ink-3">
              {lastError.id}
              {lastError.code ? ` · ${lastError.code}` : ""}
            </span>
          </Callout>
        </div>
      )}
      {models.isPending ? (
        <div className="space-y-2.5 p-4" role="status" aria-label="Đang tải danh sách model">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-[72px]" />
          ))}
        </div>
      ) : models.isError ? (
        <ErrorState error={models.error} onRetry={() => void models.refetch()} title="Không tải được danh sách model" />
      ) : items.length === 0 ? (
        <EmptyState title="Registry chưa có model nào" icon={<Boxes className="h-5 w-5" />}>
          Model xuất hiện ở đây sau khi pipeline huấn luyện xong và sinh registry.
        </EmptyState>
      ) : (
        <div className="table-wrap mt-1">
          <table className="table" data-testid="admin-models">
            <caption className="sr-only">Danh sách model và trạng thái bật/tắt, mặc định</caption>
            <thead>
              <tr>
                <th scope="col">Model</th>
                <th scope="col">Kiến trúc</th>
                <th scope="col" className="text-right">mAP@0.5:0.95</th>
                <th scope="col" className="text-right">Độ trễ</th>
                <th scope="col" className="text-right">Dung lượng</th>
                <th scope="col" className="text-right">Ngưỡng</th>
                <th scope="col">Bật</th>
                <th scope="col" className="text-right">Mặc định</th>
              </tr>
            </thead>
            <tbody>
              {items.map((m: ModelInfo) => {
                const lat = modelLatency(m);
                const busy = busyId === m.id;
                return (
                  <tr key={m.id} data-testid="admin-model-row" className={clsx(!m.enabled && "bg-paper-soft/60")}>
                    <th scope="row">
                      <span className="block text-[13.5px] font-semibold text-ink">{m.name}</span>
                      <span className="num block break-all text-[11.5px] font-normal text-ink-3">{m.id}</span>
                      <span className="mt-1 flex flex-wrap gap-1">
                        <ModelFlags model={m} />
                        {m.loaded && <Badge tone="neutral" title="Model đã nạp vào bộ nhớ của máy chủ">Đã nạp</Badge>}
                      </span>
                    </th>
                    <td>
                      <span className="block font-medium text-ink">{m.arch}</span>
                      <span className="block text-[12px] text-ink-3">
                        {m.family_label} · <span className="num">{m.imgsz} px</span> · {m.format}
                      </span>
                    </td>
                    <td className="num text-right">
                      {fmtMap(m.metrics?.map50_95)}
                      {m.metrics && <span className="block text-[11px] text-ink-3">{m.metrics.split}</span>}
                    </td>
                    <td className="num text-right">{lat ? <>{fmtMs(lat.ms)}<span className="block text-[11px] text-ink-3">{lat.device}</span></> : <span className="whitespace-nowrap text-ink-3">Chưa đo</span>}</td>
                    <td className="num text-right">{fmtMb(m.size_mb)}</td>
                    <td className="num text-right">{fmtNum(m.operating_conf, 2)}</td>
                    <td>
                      <span className="flex items-center gap-2">
                        <Switch
                          checked={m.enabled}
                          busy={busy}
                          disabled={patch.isPending}
                          label={`${m.enabled ? "Tắt" : "Bật"} model ${m.id}`}
                          onChange={(next) => patch.mutate({ id: m.id, body: { enabled: next }, label: next ? `Đã bật model ${m.id}.` : `Đã tắt model ${m.id}.` })}
                        />
                        <span className="whitespace-nowrap text-[12px] text-ink-3">{m.enabled ? "Đang bật" : "Đang tắt"}</span>
                      </span>
                    </td>
                    <td className="text-right">
                      {m.is_default ? (
                        <Badge tone="blue" icon={<Star className="h-3 w-3" aria-hidden="true" />}>
                          Đang là mặc định
                        </Badge>
                      ) : (
                        <button type="button" className="btn-secondary btn-sm" disabled={patch.isPending} aria-busy={busy} onClick={() => patch.mutate({ id: m.id, body: { is_default: true }, label: `Đã đặt ${m.id} làm model mặc định.` })}>
                          {busy && <Spinner className="h-3.5 w-3.5" label="" />}
                          Đặt mặc định
                        </button>
                      )}
                    </td>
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

// ---- Người dùng -------------------------------------------------------------------------------

const USER_PAGE_SIZE = 20;

type PendingChange = { user: User; body: { role?: Role; is_active?: boolean }; title: string; description: string; confirm: string; danger: boolean; done: string };

function UsersPanel() {
  const { user: me } = useAuth();
  const toast = useToast();
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number(params.get("page")) || 1);
  const [text, setText] = useState(params.get("q") ?? "");
  const q = useDebounced(text.trim(), 300);
  const [pending, setPending] = useState<PendingChange | null>(null);

  // từ khoá đổi → về trang 1 (page nằm trên URL)
  const effectivePage = q === (params.get("q") ?? "") ? page : 1;
  const list = useQuery({ queryKey: qk.users(effectivePage, USER_PAGE_SIZE, q), queryFn: ({ signal }) => api.users(effectivePage, USER_PAGE_SIZE, q, signal), placeholderData: keepPreviousData });

  const syncUrl = (nextPage: number, nextQ: string) => {
    const next = new URLSearchParams(params);
    if (nextPage > 1) next.set("page", String(nextPage));
    else next.delete("page");
    if (nextQ) next.set("q", nextQ);
    else next.delete("q");
    setParams(next, { replace: true });
  };
  useEffect(() => {
    if (q !== (params.get("q") ?? "")) syncUrl(1, q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const patch = useMutation({
    mutationFn: (c: PendingChange) => api.patchUser(c.user.id, c.body),
    onSuccess: (_u, c) => {
      toast.success(c.done);
      setPending(null);
      void qc.invalidateQueries({ queryKey: qk.usersAll });
    },
  });

  const askRole = (u: User, role: Role) =>
    setPending({
      user: u,
      body: { role },
      title: role === "admin" ? `Cấp quyền quản trị cho @${u.username}?` : `Hạ @${u.username} xuống người dùng thường?`,
      description: role === "admin" ? "Quản trị viên xem được dữ liệu của mọi người dùng, quản lý model và tài khoản." : "Tài khoản này sẽ chỉ còn thấy dữ liệu của chính mình và không vào được trang Quản trị.",
      confirm: role === "admin" ? "Cấp quyền quản trị" : "Hạ quyền",
      danger: role !== "admin",
      done: `Đã đổi vai trò của @${u.username} thành ${role === "admin" ? "quản trị viên" : "người dùng"}.`,
    });
  const askActive = (u: User, active: boolean) =>
    setPending({
      user: u,
      body: { is_active: active },
      title: active ? `Mở khoá tài khoản @${u.username}?` : `Khoá tài khoản @${u.username}?`,
      description: active ? "Người này sẽ đăng nhập lại được bình thường." : "Người này sẽ không đăng nhập được và các phiên đang mở sẽ bị từ chối. Dữ liệu lịch sử vẫn được giữ.",
      confirm: active ? "Mở khoá" : "Khoá tài khoản",
      danger: !active,
      done: active ? `Đã mở khoá @${u.username}.` : `Đã khoá @${u.username}.`,
    });

  const items = list.data?.items ?? [];
  const total = list.data?.total ?? 0;

  return (
    <Card>
      <CardHeader
        title="Người dùng"
        subtitle="Tìm theo tên đăng nhập hoặc họ tên. Bạn không thể tự khoá hoặc tự hạ quyền tài khoản đang đăng nhập."
        actions={
          <div className="relative w-full sm:w-72">
            <label htmlFor="user-q" className="sr-only">
              Tìm người dùng
            </label>
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-4" aria-hidden="true" />
            <input id="user-q" type="search" className="input !min-h-[36px] pl-9" placeholder="Tìm tên đăng nhập, họ tên…" value={text} onChange={(e) => setText(e.target.value)} autoComplete="off" />
          </div>
        }
      />
      {list.isPending ? (
        <div className="space-y-2.5 p-4" role="status" aria-label="Đang tải danh sách người dùng">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-[52px]" />
          ))}
        </div>
      ) : list.isError ? (
        <ErrorState error={list.error} onRetry={() => void list.refetch()} title="Không tải được danh sách người dùng" />
      ) : items.length === 0 ? (
        <EmptyState title={q ? "Không tìm thấy người dùng phù hợp" : "Chưa có người dùng"} icon={<Users className="h-5 w-5" />} action={q ? <button type="button" className="btn-secondary" onClick={() => setText("")}>Xoá từ khoá</button> : undefined}>
          {q ? `Không có tài khoản nào khớp “${q}”.` : null}
        </EmptyState>
      ) : (
        <div className={clsx("transition-opacity", list.isPlaceholderData && "opacity-60")}>
          <div className="table-wrap">
            <table className="table" data-testid="admin-users">
              <caption className="sr-only">Danh sách người dùng, vai trò và trạng thái</caption>
              <thead>
                <tr>
                  <th scope="col">Tài khoản</th>
                  <th scope="col">Vai trò</th>
                  <th scope="col">Trạng thái</th>
                  <th scope="col">Ngày tạo</th>
                  <th scope="col" className="text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {items.map((u) => {
                  const self = u.id === me?.id;
                  return (
                    <tr key={u.id} data-testid="admin-user-row">
                      <th scope="row">
                        <span className="flex items-center gap-2.5">
                          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-paper-deep text-[12px] font-semibold uppercase text-ink-2" aria-hidden="true">
                            {(u.full_name || u.username).trim().charAt(0)}
                          </span>
                          <span className="min-w-0">
                            <span className="block text-[13.5px] font-semibold text-ink">
                              {u.full_name || u.username}
                              {self && <span className="ml-1.5 text-[11.5px] font-medium text-ink-3">(bạn)</span>}
                            </span>
                            <span className="num block text-[11.5px] font-normal text-ink-3">@{u.username} · ID {u.id}</span>
                          </span>
                        </span>
                      </th>
                      <td>
                        <label htmlFor={`role-${u.id}`} className="sr-only">
                          Vai trò của {u.username}
                        </label>
                        <select id={`role-${u.id}`} className="input !min-h-[34px] w-[150px] !py-1 text-[13px]" value={u.role} disabled={self} title={self ? "Không thể tự đổi vai trò của chính mình" : undefined} onChange={(e) => e.target.value !== u.role && askRole(u, e.target.value as Role)}>
                          <option value="user">Người dùng</option>
                          <option value="admin">Quản trị viên</option>
                        </select>
                      </td>
                      <td>{u.is_active ? <Badge tone="green">Hoạt động</Badge> : <Badge tone="red" icon={<Lock className="h-3 w-3" aria-hidden="true" />}>Đã khoá</Badge>}</td>
                      <td className="num whitespace-nowrap text-[12.5px]">{fmtDate(u.created_at)}</td>
                      <td className="text-right">
                        <button type="button" className={clsx("btn-secondary btn-sm", u.is_active && !self && "!text-sign-red-deep")} disabled={self} title={self ? "Không thể tự khoá tài khoản đang đăng nhập" : undefined} onClick={() => askActive(u, !u.is_active)}>
                          {u.is_active ? <Lock className="h-3.5 w-3.5" aria-hidden="true" /> : <LockOpen className="h-3.5 w-3.5" aria-hidden="true" />}
                          {u.is_active ? "Khoá" : "Mở khoá"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="border-t border-paper-line">
            <Pagination page={effectivePage} pageSize={USER_PAGE_SIZE} total={total} busy={list.isFetching} onPage={(p) => syncUrl(p, q)} />
          </div>
        </div>
      )}

      <ConfirmDialog
        open={!!pending}
        title={pending?.title ?? ""}
        confirmLabel={pending?.confirm}
        danger={pending?.danger}
        busy={patch.isPending}
        error={patch.error}
        onCancel={() => {
          setPending(null);
          patch.reset();
        }}
        onConfirm={() => pending && patch.mutate(pending)}
      >
        <p>{pending?.description}</p>
      </ConfirmDialog>
    </Card>
  );
}

// ---- Trang -----------------------------------------------------------------------------------

export default function AdminPage() {
  useDocumentTitle("Quản trị");
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "users" ? "users" : "models";
  return (
    <>
      <PageHeader
        marker="08"
        title="Quản trị"
        description="Quản lý model dùng cho nhận diện và tài khoản người dùng. Mọi thay đổi được máy chủ kiểm tra quyền và ghi nhật ký."
        actions={
          <Segmented
            label="Phần quản trị"
            value={tab}
            onChange={(v) => setParams(v === "users" ? { tab: "users" } : {}, { replace: true })}
            options={[
              { value: "models", label: <span className="inline-flex items-center gap-1.5"><Boxes className="h-4 w-4" aria-hidden="true" />Model</span> },
              { value: "users", label: <span className="inline-flex items-center gap-1.5"><Users className="h-4 w-4" aria-hidden="true" />Người dùng</span> },
            ]}
          />
        }
      />
      {tab === "models" ? <ModelsPanel /> : <UsersPanel />}
    </>
  );
}
