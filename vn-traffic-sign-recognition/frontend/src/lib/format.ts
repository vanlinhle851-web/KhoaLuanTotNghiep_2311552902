/** Định dạng số liệu theo vi-VN (dấu phẩy thập phân). Giá trị null/undefined/NaN → "—". */

export const DASH = "—";

type Num = number | null | undefined;

function ok(v: Num): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

const cache = new Map<string, Intl.NumberFormat>();
function nf(min: number, max: number): Intl.NumberFormat {
  const key = `${min}-${max}`;
  let f = cache.get(key);
  if (!f) {
    f = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: min, maximumFractionDigits: max });
    cache.set(key, f);
  }
  return f;
}

/** Số với đúng `digits` chữ số thập phân. */
export function fmtNum(v: Num, digits = 0): string {
  return ok(v) ? nf(digits, digits).format(v) : DASH;
}

/** Số nguyên có phân tách hàng nghìn (3.216). */
export function fmtInt(v: Num): string {
  return ok(v) ? nf(0, 0).format(v) : DASH;
}

/** mAP / AP / P / R / F1: 3 chữ số thập phân (0,717). */
export function fmtMap(v: Num): string {
  return ok(v) ? nf(3, 3).format(v) : DASH;
}

/** Tỉ lệ 0..1 → phần trăm (46,7%). */
export function fmtPct(v: Num, digits = 0): string {
  return ok(v) ? `${nf(digits, digits).format(v * 100)}%` : DASH;
}

/** Độ trễ mili-giây (157 ms; 8,4 ms). */
export function fmtMs(v: Num): string {
  if (!ok(v)) return DASH;
  return `${nf(v < 100 ? 1 : 0, v < 100 ? 1 : 0).format(v)} ms`;
}

export function fmtFps(v: Num): string {
  return ok(v) ? nf(v < 10 ? 1 : 0, v < 10 ? 1 : 0).format(v) : DASH;
}

/** Chênh lệch có dấu (+0,012 / −0,008). */
export function fmtDelta(v: Num, digits = 3): string {
  if (!ok(v)) return DASH;
  const s = nf(digits, digits).format(Math.abs(v));
  if (v > 0) return `+${s}`;
  if (v < 0) return `−${s}`;
  return s;
}

export function fmtMb(v: Num): string {
  return ok(v) ? `${nf(1, 1).format(v)} MB` : DASH;
}

/**
 * Backend lưu thời gian theo UTC nhưng trả ISO không kèm múi giờ ("2026-12-05T17:08:13.55").
 * Gắn "Z" để trình duyệt không hiểu nhầm thành giờ địa phương.
 */
export function parseServerDate(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/i.test(iso);
  const d = new Date(hasZone ? iso : `${iso}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
}

const dtf = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
const df = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });

export function fmtDateTime(iso: string | null | undefined): string {
  const d = parseServerDate(iso);
  return d ? dtf.format(d) : DASH;
}

/** Chuỗi ISO không múi giờ được hiểu là giờ ghi trên máy sinh báo cáo — hiển thị nguyên giờ đó, không quy đổi. */
export function fmtWallTime(iso: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(iso ?? "");
  return m ? `${m[4]}:${m[5]} ${m[3]}/${m[2]}/${m[1]}` : DASH;
}

export function fmtDate(iso: string | null | undefined): string {
  const d = parseServerDate(iso);
  return d ? df.format(d) : DASH;
}

/** "2026-12-05" (ngày theo UTC của thống kê) → "05/12". */
export function fmtDayShort(isoDay: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDay);
  return m ? `${m[3]}/${m[2]}` : isoDay;
}

/**
 * Ngày người dùng chọn (YYYY-MM-DD, giờ địa phương) → mốc 00:00 của ngày đó đổi sang UTC, không kèm múi giờ,
 * đúng với cách backend so sánh created_at (UTC naive). Backend tự cộng 1 ngày cho date_to.
 */
export function localDayToUtcParam(day: string): string | undefined {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return undefined;
  const [y, m, d] = day.split("-").map(Number) as [number, number, number];
  const local = new Date(y, m - 1, d, 0, 0, 0);
  if (Number.isNaN(local.getTime())) return undefined;
  return local.toISOString().slice(0, 19);
}

/** Tên ngắn của model/thí nghiệm: "E04_yolo11n" → "E04". */
export function shortId(id: string): string {
  const m = /^([A-Za-z]\d{2,})/.exec(id);
  return m?.[1] ?? id;
}

export function fmtDuration(min: Num): string {
  if (!ok(min)) return DASH;
  if (min < 60) return `${nf(0, 0).format(min)} phút`;
  const h = Math.floor(min / 60);
  const m = Math.round(min - h * 60);
  return m ? `${h} giờ ${m} phút` : `${h} giờ`;
}

/** Chữ trắng hay chữ tối đọc rõ hơn trên một màu nền hex. */
export function readableOn(hex: string): "#ffffff" | "#15181c" {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m?.[1]) return "#ffffff";
  const n = parseInt(m[1], 16);
  const ch = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  const L = 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  // tương phản với trắng < 3:1 thì dùng mực tối
  return 1.05 / (L + 0.05) < 3 ? "#15181c" : "#ffffff";
}
