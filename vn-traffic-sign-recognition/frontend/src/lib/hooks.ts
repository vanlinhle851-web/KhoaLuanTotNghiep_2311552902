import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { api, qk } from "@/lib/api/endpoints";
import type { ModelInfo, Sign, SignGroup } from "@/lib/api/types";

const FALLBACK_GROUP_COLOR = "#667085";

/** Toàn bộ danh mục 52 biển + nhóm (công khai, gần như bất biến trong một phiên). */
export function useCatalog() {
  return useQuery({ queryKey: qk.signs("", ""), queryFn: ({ signal }) => api.signs("", "", signal), staleTime: 30 * 60_000 });
}

export interface GroupMeta {
  groups: SignGroup[];
  color: (group: string | null | undefined) => string;
  name: (group: string | null | undefined) => string;
  sign: (classId: number) => Sign | undefined;
  signByCode: (code: string) => Sign | undefined;
}

/** Màu + tên nhóm lấy từ GET /signs (groups[].color) — dùng nhất quán cho hộp, badge, biểu đồ. */
export function useGroupMeta(): GroupMeta {
  const { data } = useCatalog();
  return useMemo(() => {
    const groups = data?.groups ?? [];
    const byGroup = new Map(groups.map((g) => [g.group, g]));
    const byId = new Map((data?.items ?? []).map((s) => [s.id, s]));
    const byCode = new Map((data?.items ?? []).map((s) => [s.code, s]));
    return {
      groups,
      color: (g) => (g && byGroup.get(g)?.color) || FALLBACK_GROUP_COLOR,
      name: (g) => (g && byGroup.get(g)?.group_name) || g || "Không rõ nhóm",
      sign: (id) => byId.get(id),
      signByCode: (code) => byCode.get(code),
    };
  }, [data]);
}

export function useModels(enabled = true) {
  return useQuery({ queryKey: qk.models, queryFn: ({ signal }) => api.models(signal), enabled, staleTime: 30_000 });
}

/** Model đang bật (dùng được để nhận diện) + model mặc định. */
export function pickUsableModels(items: ModelInfo[] | undefined): { usable: ModelInfo[]; def: ModelInfo | undefined } {
  const usable = (items ?? []).filter((m) => m.enabled);
  return { usable, def: usable.find((m) => m.is_default) ?? usable[0] };
}

export function useDebounced<T>(value: T, delayMs = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setV(value), delayMs);
    return () => window.clearTimeout(t);
  }, [value, delayMs]);
  return v;
}

/** URL tạm cho File/Blob, tự thu hồi khi đổi file hoặc rời trang. */
export function useObjectUrl(blob: Blob | null): string | null {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!blob) {
      setUrl(null);
      return;
    }
    const u = URL.createObjectURL(blob);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [blob]);
  return url;
}

export function useDocumentTitle(title: string): void {
  useEffect(() => {
    const prev = document.title;
    document.title = `${title} · VN-TSR`;
    return () => {
      document.title = prev;
    };
  }, [title]);
}

// ---- kiểm tra ảnh phía client (phản chiếu BR-DET-01; server vẫn kiểm tra lại) ----

export const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp", "image/bmp"] as const;
export const IMAGE_ACCEPT = IMAGE_TYPES.join(",");
export const MAX_IMAGE_MB = 10;

export function validateImageFile(file: File): string | null {
  const byExt = /\.(jpe?g|png|webp|bmp)$/i.test(file.name);
  const typeOk = (IMAGE_TYPES as readonly string[]).includes(file.type) || (!file.type && byExt);
  if (!typeOk) return "Chỉ hỗ trợ ảnh JPEG, PNG, WebP hoặc BMP.";
  if (file.size === 0) return "File ảnh rỗng.";
  if (file.size > MAX_IMAGE_MB * 1024 * 1024) return `Ảnh vượt quá ${MAX_IMAGE_MB} MB (file này ${(file.size / 1024 / 1024).toFixed(1).replace(".", ",")} MB).`;
  return null;
}
