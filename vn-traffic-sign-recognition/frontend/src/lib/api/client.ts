/**
 * API client tập trung: đường dẫn tương đối /api/v1 (bản build do FastAPI phục vụ cùng origin),
 * tự gắn Bearer token, chuẩn hoá lỗi thành ApiError, tự đăng xuất khi 401.
 */

export const API_BASE = "/api/v1";
const TOKEN_KEY = "vntsr.token";

export interface FieldError {
  field: string;
  message: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: FieldError[] | null;
  /** Mã yêu cầu của server (details.request_id của lỗi 500 hoặc header X-Request-ID) — để tra log khi báo lỗi. */
  readonly requestId: string | null;

  constructor(status: number, code: string, message: string, details: FieldError[] | null = null, requestId: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }

  /** Lỗi có thể thử lại (mất mạng / máy chủ lỗi tạm thời). */
  get retryable(): boolean {
    return this.status === 0 || this.status >= 500;
  }
}

// ---- token ------------------------------------------------------------------

let token: string | null = readStoredToken();
let onUnauthorized: (() => void) | null = null;

function readStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getToken(): string | null {
  return token;
}

export function setToken(next: string | null): void {
  token = next;
  try {
    if (next) window.localStorage.setItem(TOKEN_KEY, next);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* localStorage bị chặn: token chỉ sống trong bộ nhớ của tab */
  }
}

/** AuthProvider đăng ký hàm này để xoá phiên + chuyển về trang đăng nhập khi server trả 401. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

// ---- request ----------------------------------------------------------------

type QueryValue = string | number | boolean | null | undefined;

export interface RequestOptions {
  query?: Record<string, QueryValue>;
  json?: unknown;
  form?: FormData;
  signal?: AbortSignal;
  /** Không coi 401 là hết phiên (dùng cho đăng nhập / đăng ký). */
  skipAuthHandling?: boolean;
}

export function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const qs = new URLSearchParams();
  if (query) {
    for (const [k, v] of Object.entries(query)) {
      if (v === undefined || v === null || v === "") continue;
      qs.set(k, String(v));
    }
  }
  const s = qs.toString();
  return `${API_BASE}${path}${s ? `?${s}` : ""}`;
}

function fallbackMessage(status: number): string {
  if (status === 401) return "Phiên đăng nhập không hợp lệ hoặc đã hết hạn";
  if (status === 403) return "Bạn không có quyền thực hiện thao tác này";
  if (status === 404) return "Không tìm thấy dữ liệu yêu cầu";
  if (status === 413) return "Dữ liệu gửi lên quá lớn";
  if (status === 502 || status === 503 || status === 504) return "Máy chủ chưa sẵn sàng hoặc đang quá tải. Vui lòng thử lại.";
  if (status >= 500) return "Hệ thống đang gặp sự cố. Vui lòng thử lại.";
  return `Yêu cầu không thành công (HTTP ${status})`;
}

async function toApiError(res: Response): Promise<ApiError> {
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const err = (body as { error?: { code?: unknown; message?: unknown; details?: unknown } } | null)?.error;
  const code = typeof err?.code === "string" ? err.code : res.status >= 500 ? "INTERNAL_ERROR" : "HTTP_ERROR";
  const message = typeof err?.message === "string" && err.message ? err.message : fallbackMessage(res.status);
  const details = Array.isArray(err?.details)
    ? (err.details as unknown[]).flatMap((d) => {
        const o = d as { field?: unknown; message?: unknown };
        return typeof o?.message === "string" ? [{ field: typeof o.field === "string" ? o.field : "", message: o.message }] : [];
      })
    : null;
  const rid = (err?.details as { request_id?: unknown } | null | undefined)?.request_id;
  const requestId = typeof rid === "string" && rid ? rid : res.headers.get("X-Request-ID");
  return new ApiError(res.status, code, message, details, requestId);
}

async function send(method: string, path: string, opts: RequestOptions = {}): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const sentToken = token;
  if (sentToken) headers.Authorization = `Bearer ${sentToken}`;
  let body: BodyInit | undefined;
  if (opts.form) body = opts.form;
  else if (opts.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.json);
  }

  let res: Response;
  try {
    res = await fetch(buildUrl(path, opts.query), { method, headers, body, signal: opts.signal });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError(0, "NETWORK_ERROR", "Không kết nối được tới máy chủ. Kiểm tra backend đang chạy rồi thử lại.");
  }
  if (!res.ok) {
    const err = await toApiError(res);
    // Chỉ đăng xuất khi chính token đang dùng bị từ chối (tránh đá phiên mới vì phản hồi cũ đến muộn).
    if (res.status === 401 && !opts.skipAuthHandling && sentToken && sentToken === token) onUnauthorized?.();
    throw err;
  }
  return res;
}

async function request<T>(method: string, path: string, opts?: RequestOptions): Promise<T> {
  const res = await send(method, path, opts);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const http = {
  get: <T>(path: string, opts?: RequestOptions) => request<T>("GET", path, opts),
  post: <T>(path: string, opts?: RequestOptions) => request<T>("POST", path, opts),
  patch: <T>(path: string, opts?: RequestOptions) => request<T>("PATCH", path, opts),
  delete: <T = void>(path: string, opts?: RequestOptions) => request<T>("DELETE", path, opts),
  /** Tải file (CSV…) kèm token; trả blob + tên file từ Content-Disposition. */
  async blob(path: string, opts?: RequestOptions): Promise<{ blob: Blob; filename: string | null }> {
    const res = await send("GET", path, opts);
    const cd = res.headers.get("Content-Disposition") ?? "";
    const m = /filename="?([^";]+)"?/i.exec(cd);
    return { blob: await res.blob(), filename: m?.[1] ?? null };
  },
};

/** URL ảnh gốc của một lượt nhận diện — token đi qua query để dùng được trong <img>. */
export function historyImageUrl(runId: number): string {
  return buildUrl(`/history/${runId}/image`, { token: token ?? "" });
}

/** URL WebSocket thời gian thực, dựng từ location (ws/wss + host). */
export function realtimeUrl(modelId: string | null, conf: number | null): string {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const qs = new URLSearchParams();
  qs.set("token", token ?? "");
  if (modelId) qs.set("model_id", modelId);
  if (conf !== null) qs.set("conf", conf.toFixed(2));
  return `${proto}//${window.location.host}${API_BASE}/realtime?${qs.toString()}`;
}

export function isApiError(e: unknown): e is ApiError {
  return e instanceof ApiError;
}

/** Thông điệp hiển thị cho người dùng từ một lỗi bất kỳ. */
export function errorMessage(e: unknown): string {
  // lỗi 5xx: kèm mã yêu cầu để người dùng báo lại và tra được trong log của server
  if (e instanceof ApiError) return e.status >= 500 && e.requestId ? `${e.message} (mã yêu cầu: ${e.requestId})` : e.message;
  if (e instanceof Error && e.message) return e.message;
  return "Đã xảy ra lỗi không xác định";
}
