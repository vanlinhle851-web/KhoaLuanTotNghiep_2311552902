---
name: frontend-ui-engineering
description: Kỹ thuật xây giao diện web theo từng module nghiệp vụ — feature folder theo module, route guard theo quyền, API client có kiểu sinh từ OpenAPI, form validation bằng zod phản chiếu business rule (server vẫn quyết định), quản lý server state bằng TanStack Query, đủ 4 trạng thái loading/empty/error/success, bảng dữ liệu phân trang và lọc ở server, optimistic update có rollback, map mã lỗi thành thông báo, accessibility, responsive và E2E Playwright trên backend thật. Dùng khi dựng hoặc hoàn thiện màn hình của một module, nối nút với hành động thật, làm form, hành động chuyển trạng thái, hoặc khi phát hiện nút chết, dữ liệu mock, business logic nằm trong component. Thuộc step 06 · Triển khai nghiệp vụ.
---

# Frontend UI Engineering

> **Step 06 · Triển khai nghiệp vụ** · Dùng trong: `prompts/05-frontend-module-implementation.md` (giai đoạn A → H), `prompts/07-business-logic-end-to-end.md` (Phase 4 Frontend, Phase 5) · Skill liên quan: `engineering-guardrails`, `api-contract-implementation`, `authorization-rbac`, `business-flow-implementation`, `issue-driven-development`

Giao diện **trông** chạy được chưa đủ. Mỗi control phải gọi endpoint thật, mỗi business rule phải có phản hồi đúng chỗ, mỗi lỗi server phải tới được mắt người dùng — và tất cả được chứng minh bằng test chạy trên backend thật. Ví dụ dùng xuyên suốt: Smart Parking, module `MOD-03 parking-session` (lượt gửi xe), màn hình `SCR-031` danh sách lượt gửi với nút **"Xác nhận xe ra"** (`SM-001`: `ACTIVE → AWAITING_PAYMENT` khi phí > 0, `ACTIVE → CLOSED` khi phí = 0).

## Khi nào dùng

- Dựng hoặc hoàn thiện màn hình của một module sau khi backend module đạt cổng.
- Nối form, bảng, hành động chuyển trạng thái với API thật; gỡ nút chết, số liệu cứng, mock.
- Rà a11y, responsive và viết E2E trước khi đóng cổng module.

## Đầu vào cần có

`docs/business/modules/MOD-xx-*.md`, `PERMISSION_MATRIX.md`, `BUSINESS_RULES.md` (BR có lớp `UI-hint`), `STATE_MACHINES.md`, `GLOSSARY.md`, OpenAPI đang chạy, `docs/13` (mã lỗi), `docs/09` (stack), UI hiện có.

## Quy trình

1. **Khảo sát**: router, layout, thư viện UI, cách gọi API, test, design token. Đã có UI → giữ nguyên, chỉ nối dữ liệu.
2. **Bản đồ SCR** của module (route · FR · BP/BR/SM · quyền · endpoint). Không có trong bản đồ thì không dựng.
3. **Sinh kiểu từ OpenAPI**, viết `features/<module>/api.ts` + `queryKeys`.
4. **Route guard + menu theo permission** lấy từ `/me`.
5. **Danh sách → chi tiết → form → hành động SM**, mỗi màn hình một issue/PR.
6. **4 trạng thái + map mã lỗi + optimistic/chống bấm đúp**.
7. **A11y + responsive → component test → E2E trên backend thật → build**.

## Cấu trúc feature folder theo module

```text
src/
├── app/router.tsx                 ← route, layout, RequirePermission
├── lib/api/
│   ├── schema.d.ts                ← sinh từ OpenAPI (npm run api:types) — không sửa tay
│   ├── client.ts                  ← base URL từ env, token, timeout, chuẩn hoá lỗi → ApiError
│   └── errors.ts                  ← bảng mã lỗi → thông điệp dùng chung
├── lib/auth/                      ← useAuth(), can(permission) từ GET /me
├── components/ui/                 ← nút, bảng, modal, toast… — KHÔNG import lib/api
└── features/parking-sessions/     ← một module = một thư mục
    ├── api.ts                     ← hàm gọi endpoint + sessionKeys
    ├── hooks.ts                   ← useSessions, useCheckout…
    ├── schemas.ts                 ← zod schema form (ghi chú mã BR)
    ├── pages/SessionsListPage.tsx ← SCR-031
    ├── pages/SessionDetailPage.tsx← SCR-032
    ├── pages/ReviewQueuePage.tsx  ← SCR-033 hàng đợi duyệt biển số
    ├── pages/ManualEntryPage.tsx  ← SCR-034 nhập xe vào thủ công
    └── __tests__/                 ← component test của module
e2e/mod-03-parking-sessions.spec.ts
```

## Route guard theo quyền

```tsx
// lib/auth/RequirePermission.tsx — quyền lấy từ GET /me do server cấp, không suy từ tên vai trò
export function RequirePermission({ perm, children }: { perm: Permission; children: ReactNode }) {
  const { user, isLoading, can } = useAuth();
  const location = useLocation();
  if (isLoading) return <PageSkeleton />;
  if (!user) return <Navigate to={`/login?returnTo=${encodeURIComponent(location.pathname)}`} replace />;
  if (!can(perm)) return <ForbiddenPage perm={perm} />;   // UI chặn cho tiện; server vẫn trả 403
  return <>{children}</>;
}
// router: { path: "/parking-sessions", element: <RequirePermission perm="parking_session:read"><SessionsListPage /></RequirePermission> }
```

## Lỗi chuẩn hoá và hook dữ liệu (TanStack Query v5)

```ts
// lib/api/client.ts — envelope lỗi thống nhất {error:{code,message,details,trace_id}}
export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string,
              public details?: { fields?: Record<string, string> }, public traceId?: string) { super(message); }
}
export function toApiError(status: number, body: any): ApiError {
  const e = body?.error;
  return new ApiError(status, e?.code ?? (status >= 500 ? "INTERNAL_ERROR" : "UNKNOWN_ERROR"),
                      e?.message ?? "", e?.details, e?.trace_id);
}

// features/parking-sessions/hooks.ts
export const sessionKeys = {
  all: ["parking-sessions"] as const,
  list: (q: SessionQuery) => [...sessionKeys.all, "list", q] as const,
};
export function useSessions(q: SessionQuery) {          // q = { status, lotId, plate, cursor, limit, sort } lấy từ URL
  return useQuery({ queryKey: sessionKeys.list(q), queryFn: () => sessionsApi.list(q),
                    placeholderData: keepPreviousData });
}
export function useCheckout(q: SessionQuery) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; version: number; idempotencyKey: string }) => sessionsApi.checkout(v),
    // Có tiền → KHÔNG optimistic trạng thái cuối, chỉ đánh dấu dòng "đang xử lý"
    onMutate: async (v) => {
      await qc.cancelQueries({ queryKey: sessionKeys.list(q) });
      const prev = qc.getQueryData<SessionPage>(sessionKeys.list(q));
      qc.setQueryData<SessionPage>(sessionKeys.list(q), (old) => old && {
        ...old, items: old.items.map((s) => (s.id === v.id ? { ...s, _pending: true } : s)) });
      return { prev };
    },
    onError: (_err, _v, ctx) => { if (ctx?.prev) qc.setQueryData(sessionKeys.list(q), ctx.prev); },
    onSettled: () => qc.invalidateQueries({ queryKey: sessionKeys.all }),
  });
}
```

## Màn hình mẫu — SCR-031 Danh sách lượt gửi

```tsx
export function SessionsListPage() {
  const [params, setParams] = useSearchParams();               // bộ lọc nằm trên URL
  const q = parseSessionQuery(params);                         // status, lotId, plate, cursor, limit, sort
  const { data, isPending, isError, error, refetch } = useSessions(q);
  const checkout = useCheckout(q);
  const { can } = useAuth();
  const [confirm, setConfirm] = useState<Session | null>(null);
  const idemKey = useRef<string>();

  if (isPending) return <TableSkeleton rows={10} />;
  if (isError) return <ErrorState error={error as ApiError} onRetry={refetch} />;
  if (data.items.length === 0)
    return <EmptyState title="Không có xe nào trong bãi" action={can("parking_session:check_in") && <Link to="/parking-sessions/new">Nhập xe vào thủ công</Link>} />;

  return (
    <>
      <SessionFilters value={q} onChange={(next) => setParams(toSearchParams(next))} />
      <DataTable caption="Lượt gửi xe" rows={data.items} columns={sessionColumns}
        rowActions={(s) => s.allowed_actions.includes("checkout") && can("parking_session:check_out") && (
          <Button disabled={s._pending} aria-busy={s._pending}
                  onClick={() => { idemKey.current = crypto.randomUUID(); setConfirm(s); }}>
            {s._pending ? "Đang xử lý…" : "Xác nhận xe ra"}
          </Button>)} />
      <CursorPager next={data.next_cursor} onNext={(c) => setParams(toSearchParams({ ...q, cursor: c }))} />
      <ConfirmDialog open={!!confirm} title={`Xác nhận xe ${confirm?.plate} ra bãi?`}
        description="Phí được server tính theo BR-010, BR-011 với bảng giá có hiệu lực lúc xe vào (BR-015)."
        onCancel={() => setConfirm(null)}
        onConfirm={() => confirm && checkout.mutate(
          { id: confirm.id, version: confirm.version, idempotencyKey: idemKey.current! },
          { onSuccess: (r) => toast.success(r.status === "CLOSED" ? "Xe đã ra (miễn phí)" : `Chờ thanh toán ${formatVnd(r.fee)}`),
            onError: (e) => toast.error(messageFor(e as ApiError)),
            onSettled: () => setConfirm(null) })} />
    </>
  );
}
```

Điểm cần thấy trong mẫu: nút chỉ hiện khi **server** cho phép (`allowed_actions`) và người dùng có permission; phí lấy từ kết quả server; khoá nút khi đang gửi; cùng `idemKey` cho mọi lần thử lại của một lần bấm.

## Form + zod phản chiếu BR

```ts
// features/parking-sessions/schemas.ts — client chỉ gợi ý sớm; server là nơi quyết định
export const manualEntrySchema = z.object({
  plate: z.string().trim().toUpperCase()
    .regex(/^\d{2}[A-Z][A-Z0-9]?-?\d{3}\.?\d{2}$/, "Biển số không đúng định dạng"), // BR-001 (mẫu thật lấy từ BUSINESS_RULES)
  lotId: z.string().uuid(),
  vehicleType: z.enum(["CAR", "MOTORBIKE"]),                                        // enum sinh từ OpenAPI
  enteredAt: z.coerce.date().refine((d) => d <= new Date(), "Giờ vào không được ở tương lai"), // BR-005
});
// Lỗi server: VALIDATION_ERROR / INVALID_PLATE → với mỗi details.fields[k] gọi setError(k, { message })
// BR-003 (biển số đang có lượt mở) chỉ server kiểm → map mã SESSION_ALREADY_OPEN vào trường plate
```

## Map mã lỗi → thông điệp → hành động UI

| Mã lỗi (theo `docs/13`) | HTTP | Thông điệp | Hành động UI |
|---|---|---|---|
| `VALIDATION_ERROR` · `INVALID_PLATE` | 422 | Lỗi từng trường | Gắn vào trường, focus trường đầu |
| `SESSION_ALREADY_OPEN` | 409 | Xe này đang ở trong bãi (BR-003) | Gắn vào trường biển số, gợi ý mở lượt đang mở |
| `INVALID_STATE_TRANSITION` | 409 | Lượt gửi này đã được xử lý | Tải lại dòng, ẩn nút |
| `CONCURRENT_MODIFICATION` | 409 | Dữ liệu vừa được người khác cập nhật | Tải lại, giữ thao tác đang nhập |
| `PERMISSION_DENIED` | 403 | Bạn không có quyền thực hiện thao tác này | Ẩn hành động, không thử lại |
| `FORBIDDEN_LOT` | 403 | Bạn không phụ trách bãi này (BR-020) | Bỏ chọn bãi, không thử lại |
| `UNAUTHENTICATED` | 401 | — | Chuyển đăng nhập, giữ `returnTo` |
| `PARKING_SESSION_NOT_FOUND` | 404 | Không tìm thấy lượt gửi | Về danh sách |
| `INTERNAL_ERROR` / mất mạng | 5xx | Hệ thống đang gặp sự cố, vui lòng thử lại | Nút thử lại + hiện `trace_id` |

Mã lỗi trên là ví dụ — danh sách thật lấy từ `docs/13` và OpenAPI. Mã không có trong bảng → thông điệp chung + `trace_id` và ghi thiếu sót.

## 4 trạng thái

| Trạng thái | Phải có | Không được |
|---|---|---|
| Loading | Skeleton giữ bố cục; nút gửi khoá + chỉ báo | Màn trắng, layout nhảy |
| Empty | Lý do trống + hành động tiếp theo (theo quyền) | Bảng trống không lời |
| Error | Thông điệp theo mã lỗi + thử lại + `trace_id` | Stack trace, một câu chung cho mọi lỗi |
| Success | Dữ liệu thật; xác nhận qua `aria-live`; làm mới dữ liệu liên quan | Báo thành công trước khi server trả |

## E2E Playwright trên backend thật

```ts
test("SM-001 / BR-010: nhân viên bãi xác nhận xe ra, chuyển sang chờ thanh toán", async ({ page, request }) => {
  const s = await seedActiveSession(request, { plate: "51G-123.45", lot: "LOT-A", minutesAgo: 90 }); // seed qua API thật
  await loginAs(page, "staff.lot-a");
  await page.goto("/parking-sessions?status=ACTIVE");
  const row = page.getByRole("row", { name: /51G-123\.45/ });
  await row.getByRole("button", { name: "Xác nhận xe ra" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Xác nhận" }).click();
  await expect(page.getByRole("status")).toContainText("Chờ thanh toán");    // 90 phút > 15 phút miễn phí
  await expect(row).toHaveCount(0);                                   // không còn trong lọc ACTIVE
});
test("BR-020: nhân viên bãi B không thấy lượt gửi của bãi A", async ({ page, request }) => {
  const s = await seedActiveSession(request, { plate: "30A-999.99", lot: "LOT-A" });
  await loginAs(page, "staff.lot-b");
  await page.goto(`/parking-sessions/${s.id}`);                      // API trả 404 PARKING_SESSION_NOT_FOUND
  await expect(page.getByRole("heading", { name: /không tìm thấy lượt gửi/i })).toBeVisible();
});
```

Mỗi module tối thiểu: happy path của từng use case + không quyền + chuyển trạng thái sai + validation + xung đột phiên bản.

## Checklist a11y và responsive

- [ ] Thao tác chính làm được bằng bàn phím; focus nhìn thấy; modal giữ và trả focus.
- [ ] Input có `<label>`; icon-button có `aria-label`; bảng có `caption`/tiêu đề cột; thông báo động dùng `aria-live`.
- [ ] Trạng thái có chữ, không chỉ màu; tương phản đạt WCAG AA.
- [ ] 360px / 768px / 1280px: không cuộn ngang trang, bảng có dạng thẻ hoặc cuộn trong khung, vùng chạm ≥ 44px.

## Giữ nguyên UI đã có

Trích token hiện có thành một nguồn, không đổi giá trị; component mới dùng lại component cũ; không đổi route hay điều hướng khi chưa duyệt; mọi thay đổi thiết kế liệt kê kèm lý do và ảnh trước/sau.

## Sai lầm thường gặp

| Sai | Đúng |
|---|---|
| Ẩn nút theo `role === "ADMIN"` viết cứng | `can(permission)` từ `/me` + `allowed_actions` từ API |
| Tính phí, kiểm tra trùng biển số trong component | Server tính và kiểm; UI hiển thị kết quả và lỗi |
| Hiện "Đã ra" ngay khi bấm (optimistic có tiền) | Chỉ "Đang xử lý…", chờ server trả |
| Lọc 10.000 dòng ở trình duyệt | `cursor/limit/sort/filter` lên API, giữ trên URL |
| Kiểu dữ liệu viết tay lệch OpenAPI | Sinh từ OpenAPI, CI kiểm trôi bằng `git diff --exit-code` |
| E2E chạy trên fixture rồi báo module xong | E2E trên backend thật với seed tái lập |
| `catch {}` rỗng, toast "Có lỗi xảy ra" cho mọi lỗi | Map theo mã lỗi, có `trace_id` |

## Đầu ra & tiêu chí đạt

- [ ] Mọi use case của module có SCR trong `UI_SCREEN_MAP.md`, nối endpoint thật.
- [ ] Kiểu sinh từ OpenAPI, không trôi; lỗi chuẩn hoá thành `ApiError`, bảng mã lỗi đầy đủ.
- [ ] Route và hành động theo permission; hành động SM chỉ hiện khi hợp lệ.
- [ ] Form phản chiếu BR `UI-hint` (ghi mã BR), lỗi server gắn đúng trường.
- [ ] Đủ 4 trạng thái; không optimistic kết quả có tiền; chống bấm đúp bằng khoá nút + `Idempotency-Key`.
- [ ] Không mock trong luồng chính; fixture dev (nếu có) tắt mặc định và đã liệt kê.
- [ ] Component test + E2E (happy path + nhánh lỗi) pass trên backend thật; lint, typecheck, build pass — có output.
