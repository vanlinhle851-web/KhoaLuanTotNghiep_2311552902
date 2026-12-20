/** Hàm gọi endpoint + query key dùng chung cho TanStack Query. Mọi lời gọi đi qua lib/api/client. */
import { http } from "./client";
import type {
  CompareResponse,
  DatasetStats,
  ExperimentSummary,
  Feedback,
  HistoryQuery,
  ModelInfo,
  Paged,
  Role,
  Run,
  Sign,
  SignsResponse,
  StatsOverview,
  TokenOut,
  User,
} from "./types";

export const qk = {
  me: ["auth", "me"] as const,
  signs: (q: string, group: string) => ["signs", { q, group }] as const,
  models: ["models"] as const,
  history: (q: HistoryQuery) => ["history", "list", q] as const,
  historyAll: ["history"] as const,
  run: (id: number) => ["history", "run", id] as const,
  stats: (days: number, mine: boolean) => ["stats", { days, mine }] as const,
  statsAll: ["stats"] as const,
  summary: ["experiments", "summary"] as const,
  dataset: ["experiments", "dataset"] as const,
  users: (page: number, pageSize: number, q: string) => ["admin", "users", { page, pageSize, q }] as const,
  usersAll: ["admin", "users"] as const,
};

export const api = {
  // ---- auth -----------------------------------------------------------------
  login: (username: string, password: string) =>
    http.post<TokenOut>("/auth/login", { json: { username, password }, skipAuthHandling: true }),
  register: (body: { username: string; full_name: string; password: string }) =>
    http.post<TokenOut>("/auth/register", { json: body, skipAuthHandling: true }),
  me: (signal?: AbortSignal) => http.get<User>("/auth/me", { signal }),

  // ---- danh mục + model -------------------------------------------------------
  signs: (q = "", group = "", signal?: AbortSignal) => http.get<SignsResponse>("/signs", { query: { q, group }, signal }),
  sign: (id: number) => http.get<Sign>(`/signs/${id}`),
  models: (signal?: AbortSignal) => http.get<{ items: ModelInfo[] }>("/models", { signal }),
  patchModel: (id: string, body: { enabled?: boolean; is_default?: boolean }) =>
    http.patch<ModelInfo>(`/admin/models/${encodeURIComponent(id)}`, { json: body }),

  // ---- nhận diện --------------------------------------------------------------
  detect(image: Blob, filename: string, opts: { modelId?: string | null; conf?: number | null; kind?: "image" | "snapshot" }) {
    const form = new FormData();
    form.append("image", image, filename);
    if (opts.modelId) form.append("model_id", opts.modelId);
    if (opts.conf !== null && opts.conf !== undefined) form.append("conf", opts.conf.toFixed(2));
    form.append("kind", opts.kind ?? "image");
    return http.post<Run>("/detect", { form });
  },
  compare(image: Blob, filename: string, modelIds: string[], conf: number | null) {
    const form = new FormData();
    form.append("image", image, filename);
    form.append("model_ids", modelIds.join(","));
    if (conf !== null) form.append("conf", conf.toFixed(2));
    return http.post<CompareResponse>("/compare", { form });
  },

  // ---- lịch sử ----------------------------------------------------------------
  history: (q: HistoryQuery, signal?: AbortSignal) =>
    http.get<Paged<Run>>("/history", { query: { ...q, class_id: q.class_id ?? undefined, mine: q.mine ? "true" : undefined }, signal }),
  run: (id: number, signal?: AbortSignal) => http.get<Run>(`/history/${id}`, { signal }),
  deleteRun: (id: number) => http.delete(`/history/${id}`),
  feedback: (runId: number, itemId: number, feedback: Feedback | null) =>
    http.patch<Run>(`/history/${runId}/items/${itemId}`, { json: { feedback } }),
  exportCsv: (q: Omit<HistoryQuery, "page" | "page_size">) =>
    http.blob("/history/export.csv", { query: { ...q, class_id: q.class_id ?? undefined, mine: q.mine ? "true" : undefined } }),

  // ---- thống kê + nghiên cứu ----------------------------------------------------
  stats: (days: number, mine: boolean, signal?: AbortSignal) =>
    http.get<StatsOverview>("/stats/overview", { query: { days, mine: mine ? "true" : undefined }, signal }),
  summary: (signal?: AbortSignal) => http.get<ExperimentSummary>("/experiments/summary", { signal }),
  dataset: (signal?: AbortSignal) => http.get<DatasetStats>("/experiments/dataset", { signal }),

  // ---- quản trị ---------------------------------------------------------------
  users: (page: number, pageSize: number, q: string, signal?: AbortSignal) =>
    http.get<Paged<User>>("/admin/users", { query: { page, page_size: pageSize, q }, signal }),
  patchUser: (id: number, body: { role?: Role; is_active?: boolean }) => http.patch<User>(`/admin/users/${id}`, { json: body }),
};
