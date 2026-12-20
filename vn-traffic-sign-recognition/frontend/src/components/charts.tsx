/**
 * Nền tảng biểu đồ dùng chung (Recharts + HTML): màu chuỗi đã kiểm bằng validator của skill dataviz
 * (thứ tự cố định, không xoay vòng), tooltip "giá trị trước – nhãn sau", chú giải, và BarList (cột ngang HTML
 * kèm số — vừa là biểu đồ vừa là bảng nên không phụ thuộc tooltip).
 */
import clsx from "clsx";
import type { ReactNode } from "react";

/** Màu định danh chuỗi (tối đa 6) — thứ tự cố định: xanh dương, cam, ngọc, vàng, hồng, lục. */
export const SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"] as const;
export const MAX_SERIES = SERIES_COLORS.length;

/** Thang thứ bậc một sắc (sáng → đậm): nhỏ / vừa / lớn, hoặc mAP@0.5 / mAP@0.5:0.95. */
export const ORDINAL_BLUES = ["#84b9f3", "#338ced", "#0f4a96"] as const;
export const ACCENT = "#257de0";
export const MUTED_MARK = "#b4bcc6";

export const AXIS_TICK = { fontSize: 11, fill: "#676d77" } as const;
export const GRID_STROKE = "#ebe9e3";
export const AXIS_STROKE = "#c9c6bd";

export interface TipRow {
  key: string;
  label: string;
  value: string;
  color?: string;
  /** line = nét (đường), box = ô (cột), dot = chấm */
  mark?: "line" | "box" | "dot";
}

/** Khung tooltip: tiêu đề nhỏ, mỗi dòng "giá trị đậm + tên chuỗi". */
export function TipBox({ title, rows, footer }: { title?: ReactNode; rows: TipRow[]; footer?: ReactNode }) {
  return (
    <div className="pointer-events-none max-w-[280px] rounded-lg border border-paper-line bg-white px-3 py-2 text-[12px] shadow-lift">
      {title && <p className="mb-1 font-semibold text-ink">{title}</p>}
      <ul className="space-y-0.5">
        {rows.map((r) => (
          <li key={r.key} className="flex items-center gap-2">
            {r.color && (
              <span
                className={clsx("shrink-0", r.mark === "line" ? "h-[3px] w-3 rounded-full" : r.mark === "dot" ? "h-2 w-2 rounded-full" : "h-2.5 w-2.5 rounded-[2px]")}
                style={{ background: r.color }}
                aria-hidden="true"
              />
            )}
            <span className="num font-semibold text-ink">{r.value}</span>
            <span className="min-w-0 truncate text-ink-3">{r.label}</span>
          </li>
        ))}
      </ul>
      {footer && <div className="mt-1.5 border-t border-paper-line pt-1.5 text-[11.5px] text-ink-3">{footer}</div>}
    </div>
  );
}

export interface LegendItem {
  key: string;
  label: ReactNode;
  color: string;
  mark?: "line" | "box" | "dot";
}

export function ChartLegend({ items, className, label = "Chú giải" }: { items: LegendItem[]; className?: string; label?: string }) {
  if (items.length === 0) return null;
  return (
    <ul className={clsx("flex flex-wrap gap-x-4 gap-y-1.5", className)} aria-label={label}>
      {items.map((it) => (
        <li key={it.key} className="inline-flex items-center gap-1.5 text-[12px] text-ink-2">
          <span className={clsx("shrink-0", it.mark === "line" ? "h-[3px] w-4 rounded-full" : it.mark === "dot" ? "h-2.5 w-2.5 rounded-full" : "h-2.5 w-2.5 rounded-[2px]")} style={{ background: it.color }} aria-hidden="true" />
          {it.label}
        </li>
      ))}
    </ul>
  );
}

export interface BarListRow {
  key: string | number;
  label: ReactNode;
  /** tên đầy đủ cho title + trình đọc màn hình */
  name: string;
  value: number | null;
  display: string;
  color: string;
  lead?: ReactNode;
  trail?: ReactNode;
  muted?: boolean;
}

/**
 * Danh sách cột ngang: nhãn · thanh mảnh · số. Mỗi dòng là một phần tử danh sách có số hiển thị sẵn
 * (không cần hover), thanh bo đầu dữ liệu 4px, vuông ở gốc.
 */
export function BarList({ rows, max, labelWidth = "minmax(96px, 30%)", className, ariaLabel, dense }: { rows: BarListRow[]; max?: number; labelWidth?: string; className?: string; ariaLabel: string; dense?: boolean }) {
  const top = max ?? Math.max(0, ...rows.map((r) => r.value ?? 0));
  return (
    <ul className={clsx("w-full", className)} aria-label={ariaLabel}>
      {rows.map((r) => {
        const pct = top > 0 && r.value !== null ? Math.max(0, Math.min(100, (r.value / top) * 100)) : 0;
        return (
          <li
            key={r.key}
            title={`${r.name}: ${r.display}`}
            className={clsx("group grid items-center gap-x-3 rounded-md px-1.5 transition-colors hover:bg-paper-soft", dense ? "min-h-[24px] py-px" : "min-h-[30px] py-0.5", r.muted && "opacity-55")}
            style={{ gridTemplateColumns: `${labelWidth} minmax(0, 1fr) auto` }}
          >
            <span className="flex min-w-0 items-center gap-2 text-[12.5px] text-ink-2">
              {r.lead}
              <span className="min-w-0 truncate">{r.label}</span>
            </span>
            <span className="relative block h-[10px] rounded-r-[4px] bg-paper-deep/60" aria-hidden="true">
              <span className="absolute inset-y-0 left-0 rounded-r-[4px] transition-[width] duration-500 ease-out group-hover:brightness-95" style={{ width: `${pct}%`, minWidth: r.value ? 2 : 0, background: r.color }} />
            </span>
            <span className="num flex items-center justify-end gap-2 text-right text-[12.5px] font-semibold text-ink">
              {r.display}
              {r.trail}
            </span>
          </li>
        );
      })}
    </ul>
  );
}

/** Thanh phân đoạn cao (≤ 6 phần của một tổng): in tỉ lệ bên trong khi đủ chỗ, kèm chú giải tên. */
export function SegmentedBar({ parts, ariaLabel, format }: { parts: { key: string; label: string; value: number; color: string; textColor?: string }[]; ariaLabel: string; format: (share: number, value: number) => string }) {
  const total = parts.reduce((s, p) => s + p.value, 0);
  if (total <= 0) return null;
  return (
    <div>
      <div className="flex h-7 w-full gap-[2px]" role="img" aria-label={`${ariaLabel}: ${parts.map((p) => `${p.label} ${format(p.value / total, p.value)}`).join(", ")}`}>
        {parts
          .filter((p) => p.value > 0)
          .map((p) => {
            const share = p.value / total;
            return (
              <div key={p.key} className="flex min-w-[3px] items-center rounded-[4px] px-1.5" style={{ width: `${share * 100}%`, background: p.color }} title={`${p.label}: ${format(share, p.value)}`}>
                {share >= 0.12 && (
                  <span className="num truncate text-[11.5px] font-semibold" style={{ color: p.textColor ?? "#ffffff" }}>
                    {format(share, p.value)}
                  </span>
                )}
              </div>
            );
          })}
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1">
        {parts.map((p) => (
          <li key={p.key} className="inline-flex items-center gap-1.5 text-[12px] text-ink-2">
            <span className="h-2.5 w-2.5 rounded-[2px]" style={{ background: p.color }} aria-hidden="true" />
            {p.label}
            {p.value / total < 0.12 && <span className="num text-ink-3">{format(p.value / total, p.value)}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Khối "chưa có dữ liệu" cho một phần biểu đồ. */
export function NoData({ title = "Chưa có dữ liệu", children, className }: { title?: string; children?: ReactNode; className?: string }) {
  return (
    <div className={clsx("flex min-h-[150px] flex-col items-center justify-center gap-1.5 rounded-lg border border-dashed border-asphalt-300 bg-paper-soft px-5 py-8 text-center", className)} data-nodata>
      <p className="text-[13.5px] font-semibold text-ink-2">{title}</p>
      {children && <div className="max-w-lg text-[12.5px] leading-relaxed text-ink-3">{children}</div>}
    </div>
  );
}
