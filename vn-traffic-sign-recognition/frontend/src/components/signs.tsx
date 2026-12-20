/** Thành phần hiển thị biển báo: ký hiệu hình dạng theo nhóm, tấm mã biển, ảnh minh hoạ lớp. */
import clsx from "clsx";
import { useState } from "react";
import { useGroupMeta } from "@/lib/hooks";

/**
 * Ký hiệu hình học của nhóm biển — để nhóm không chỉ phân biệt bằng màu:
 * nguy hiểm = tam giác, cấm = vòng tròn viền, hiệu lệnh = đĩa đặc, chỉ dẫn = vuông đặc, phụ = chữ nhật viền, khác = hình thoi.
 */
export function GroupGlyph({ group, color, size = 12, className }: { group: string; color: string; size?: number; className?: string }) {
  const common = { width: size, height: size, viewBox: "0 0 12 12", className: clsx("shrink-0", className), "aria-hidden": true } as const;
  switch (group) {
    case "nguy_hiem":
      return (
        <svg {...common}>
          <path d="M6 1.2 11.2 10.6H0.8Z" fill={color} stroke={color} strokeWidth="1" strokeLinejoin="round" />
        </svg>
      );
    case "cam":
      return (
        <svg {...common}>
          <circle cx="6" cy="6" r="4.1" fill="#fff" stroke={color} strokeWidth="2.6" />
        </svg>
      );
    case "hieu_lenh":
      return (
        <svg {...common}>
          <circle cx="6" cy="6" r="5.2" fill={color} />
        </svg>
      );
    case "chi_dan":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="10" height="10" rx="1.8" fill={color} />
        </svg>
      );
    case "phu":
      return (
        <svg {...common}>
          <rect x="1" y="3" width="10" height="6" rx="1" fill="#fff" stroke={color} strokeWidth="1.8" />
        </svg>
      );
    case "khac":
      return (
        <svg {...common}>
          <path d="M6 0.8 11.2 6 6 11.2 0.8 6Z" fill={color} />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <circle cx="6" cy="6" r="3" fill={color} />
        </svg>
      );
  }
}

/** Nhãn nhóm: ký hiệu + tên nhóm (màu lấy từ API). */
export function GroupBadge({ group, name, className, short }: { group: string; name?: string; className?: string; short?: boolean }) {
  const meta = useGroupMeta();
  const full = name ?? meta.name(group);
  const label = short ? full.replace(/^Biển (báo )?/i, "").replace(/^./, (c) => c.toUpperCase()) : full;
  return (
    <span className={clsx("inline-flex items-center gap-1.5 whitespace-nowrap text-[12px] font-medium text-ink-2", className)} title={full}>
      <GroupGlyph group={group} color={meta.color(group)} />
      {label}
    </span>
  );
}

/** Tấm mã biển (P.102) — chữ mono trên nền trắng, viền theo màu nhóm. */
export function SignPlate({ code, group, size = "md", className }: { code: string; group: string; size?: "sm" | "md" | "lg"; className?: string }) {
  const meta = useGroupMeta();
  const color = meta.color(group);
  return (
    <span
      className={clsx(
        "num inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border-[1.5px] bg-white font-semibold text-ink",
        size === "sm" ? "px-1.5 py-px text-[11px]" : size === "lg" ? "px-2.5 py-1 text-[15px]" : "px-2 py-0.5 text-[12.5px]",
        className,
      )}
      style={{ borderColor: color }}
    >
      <GroupGlyph group={group} color={color} size={size === "lg" ? 13 : 10} />
      {code}
    </span>
  );
}

/** Ảnh minh hoạ của lớp biển (/reports/signs/{id}.jpg) — có phương án dự phòng khi thiếu ảnh. */
export function SignThumb({ classId, code, name, group, size = 44, className }: { classId: number; code: string; name: string; group: string; size?: number; className?: string }) {
  const meta = useGroupMeta();
  const [failed, setFailed] = useState(false);
  const color = meta.color(group);
  return (
    <span
      className={clsx("relative inline-flex shrink-0 items-center justify-center overflow-hidden rounded-lg border border-paper-line bg-paper-soft", className)}
      style={{ width: size, height: size }}
    >
      {failed ? (
        <GroupGlyph group={group} color={color} size={Math.round(size * 0.5)} />
      ) : (
        <img
          src={`/reports/signs/${classId}.jpg`}
          alt={`Ảnh minh hoạ biển ${code} – ${name}`}
          loading="lazy"
          decoding="async"
          width={size}
          height={size}
          className="h-full w-full object-cover"
          onError={() => setFailed(true)}
        />
      )}
    </span>
  );
}

/** Chú giải nhóm biển dùng dưới biểu đồ / ảnh. */
export function GroupLegend({ groups, className }: { groups?: string[]; className?: string }) {
  const meta = useGroupMeta();
  const list = groups ? meta.groups.filter((g) => groups.includes(g.group)) : meta.groups;
  if (list.length === 0) return null;
  return (
    <ul className={clsx("flex flex-wrap gap-x-4 gap-y-1.5", className)} aria-label="Chú giải nhóm biển">
      {list.map((g) => (
        <li key={g.group} className="inline-flex items-center gap-1.5 text-[12px] text-ink-2">
          <GroupGlyph group={g.group} color={g.color} />
          {g.group_name}
        </li>
      ))}
    </ul>
  );
}
