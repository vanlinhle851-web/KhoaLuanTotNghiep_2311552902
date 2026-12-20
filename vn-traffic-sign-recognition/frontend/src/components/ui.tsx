/** Thành phần giao diện dùng chung — không gọi API. */
import clsx from "clsx";
import { AlertTriangle, ChevronLeft, ChevronRight, Inbox, Loader2, RotateCw, X } from "lucide-react";
import { useEffect, useId, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { errorMessage, isApiError } from "@/lib/api/client";
import { fmtInt } from "@/lib/format";

// ---- trạng thái ---------------------------------------------------------------

export function Spinner({ className, label = "Đang tải" }: { className?: string; label?: string }) {
  return <Loader2 className={clsx("animate-spin", className ?? "h-4 w-4")} role="img" aria-label={label} />;
}

export function LoadingBlock({ label = "Đang tải dữ liệu…", className }: { label?: string; className?: string }) {
  return (
    <div className={clsx("flex min-h-[180px] flex-col items-center justify-center gap-3 text-ink-3", className)} role="status" aria-live="polite">
      <Spinner className="h-6 w-6 text-sign-blue" label="" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("skeleton", className)} aria-hidden="true" />;
}

export function EmptyState({
  title,
  children,
  icon,
  action,
  className,
  compact,
}: {
  title: string;
  children?: ReactNode;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
  compact?: boolean;
}) {
  return (
    <div className={clsx("flex flex-col items-center justify-center text-center", compact ? "gap-2 px-4 py-8" : "gap-3 px-6 py-12", className)}>
      <div className="flex h-11 w-11 items-center justify-center rounded-full border border-dashed border-asphalt-300 bg-paper-soft text-ink-3" aria-hidden="true">
        {icon ?? <Inbox className="h-5 w-5" />}
      </div>
      <p className="text-[15px] font-semibold text-ink">{title}</p>
      {children && <div className="max-w-md text-[13px] leading-relaxed text-ink-3">{children}</div>}
      {action && <div className="mt-1">{action}</div>}
    </div>
  );
}

export function ErrorState({
  error,
  onRetry,
  title = "Không tải được dữ liệu",
  className,
  compact,
}: {
  error: unknown;
  onRetry?: () => void;
  title?: string;
  className?: string;
  compact?: boolean;
}) {
  const code = isApiError(error) ? error.code : null;
  return (
    <div role="alert" className={clsx("flex flex-col items-center justify-center text-center", compact ? "gap-2 px-4 py-8" : "gap-3 px-6 py-12", className)}>
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-sign-red-soft text-sign-red" aria-hidden="true">
        <AlertTriangle className="h-5 w-5" />
      </div>
      <p className="text-[15px] font-semibold text-ink">{title}</p>
      <p className="max-w-md text-[13px] leading-relaxed text-ink-2">{errorMessage(error)}</p>
      {code && <p className="num text-[11px] text-ink-4">Mã lỗi: {code}</p>}
      {onRetry && (
        <button type="button" className="btn-secondary mt-1" onClick={onRetry}>
          <RotateCw className="h-4 w-4" aria-hidden="true" />
          Thử lại
        </button>
      )}
    </div>
  );
}

/** Dòng thông báo lỗi/ghi chú gắn trong form hoặc thẻ. */
export function Callout({ tone = "info", title, children, className, action }: { tone?: "info" | "warn" | "error" | "success"; title?: string; children?: ReactNode; className?: string; action?: ReactNode }) {
  const tones = {
    info: "border-sign-blue/25 bg-sign-blue-soft text-ink",
    warn: "border-sign-amber/40 bg-sign-amber-soft text-ink",
    error: "border-sign-red/30 bg-sign-red-soft text-ink",
    success: "border-sign-green/30 bg-sign-green-soft text-ink",
  } as const;
  const bars = { info: "bg-sign-blue", warn: "bg-sign-amber", error: "bg-sign-red", success: "bg-sign-green" } as const;
  return (
    <div role={tone === "error" ? "alert" : "note"} className={clsx("relative flex gap-3 overflow-hidden rounded-lg border py-2.5 pl-4 pr-3 text-[13px] leading-relaxed", tones[tone], className)}>
      <span className={clsx("absolute inset-y-0 left-0 w-1", bars[tone])} aria-hidden="true" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className="text-ink-2">{children}</div>}
      </div>
      {action && <div className="shrink-0 self-center">{action}</div>}
    </div>
  );
}

// ---- nhãn ---------------------------------------------------------------------

type Tone = "neutral" | "blue" | "green" | "amber" | "red" | "violet" | "dark";
const BADGE_TONES: Record<Tone, string> = {
  neutral: "border-paper-line bg-paper-soft text-ink-2",
  blue: "border-sign-blue/30 bg-sign-blue-soft text-sign-blue-deep",
  green: "border-sign-green/30 bg-sign-green-soft text-sign-green-deep",
  amber: "border-sign-amber/40 bg-sign-amber-soft text-sign-amber-deep",
  red: "border-sign-red/30 bg-sign-red-soft text-sign-red-deep",
  violet: "border-sign-violet/30 bg-[#F4F3FF] text-[#5925DC]",
  dark: "border-asphalt-800 bg-asphalt-800 text-white",
};

export function Badge({ tone = "neutral", children, className, title, icon }: { tone?: Tone; children: ReactNode; className?: string; title?: string; icon?: ReactNode }) {
  return (
    <span title={title} className={clsx("inline-flex items-center gap-1 whitespace-nowrap rounded-md border px-1.5 py-0.5 text-[11px] font-semibold leading-4", BADGE_TONES[tone], className)}>
      {icon}
      {children}
    </span>
  );
}

// ---- bố cục -------------------------------------------------------------------

/** Tiêu đề trang với "cột mốc" số màn hình. */
export function PageHeader({ marker, title, description, actions }: { marker: string; title: string; description?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-5 flex flex-wrap items-end justify-between gap-x-6 gap-y-3 animate-fade-up">
      <div className="flex min-w-0 items-start gap-3.5">
        <div className="mt-0.5 flex h-11 w-11 shrink-0 flex-col items-center justify-center rounded-lg border-2 border-white bg-sign-blue text-white shadow-plate ring-1 ring-sign-blue-deep" aria-hidden="true">
          <span className="text-[8px] font-semibold uppercase leading-none tracking-[0.14em] text-white/80">TSR</span>
          <span className="num mt-0.5 text-[15px] font-semibold leading-none">{marker}</span>
        </div>
        <div className="min-w-0">
          <h1 className="text-[22px] leading-7 sm:text-2xl">{title}</h1>
          {description && <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-ink-3">{description}</p>}
        </div>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function Card({ children, className, as: Tag = "section", ...rest }: { children: ReactNode; className?: string; as?: "section" | "div" | "article" | "aside" } & React.HTMLAttributes<HTMLElement>) {
  return (
    <Tag className={clsx("card", className)} {...rest}>
      {children}
    </Tag>
  );
}

export function CardHeader({ title, subtitle, actions, className, id }: { title: ReactNode; subtitle?: ReactNode; actions?: ReactNode; className?: string; id?: string }) {
  return (
    <div className={clsx("flex flex-wrap items-start justify-between gap-x-4 gap-y-2 border-b border-paper-line/80 px-4 py-3 sm:px-5", className)}>
      <div className="min-w-0">
        <h2 id={id} className="text-[15px] leading-6">
          {title}
        </h2>
        {subtitle && <div className="mt-0.5 text-[12.5px] leading-relaxed text-ink-3">{subtitle}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

// ---- điều khiển ----------------------------------------------------------------

export interface SegOption<T extends string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
  title?: string;
}

/** Nhóm nút chọn một (radio dạng phân đoạn). */
export function Segmented<T extends string>({ value, onChange, options, label, size = "md", className }: { value: T; onChange: (v: T) => void; options: SegOption<T>[]; label: string; size?: "sm" | "md"; className?: string }) {
  return (
    <div role="radiogroup" aria-label={label} className={clsx("inline-flex max-w-full flex-wrap rounded-lg border border-paper-line bg-paper-soft p-0.5", className)}>
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={active}
            disabled={o.disabled}
            title={o.title}
            onClick={() => onChange(o.value)}
            className={clsx(
              "rounded-md font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-45",
              size === "sm" ? "min-h-[28px] px-2.5 text-[12px]" : "min-h-[34px] px-3 text-[13px]",
              active ? "bg-white text-ink shadow-plate ring-1 ring-paper-line" : "text-ink-3 hover:text-ink",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

export function Switch({ checked, onChange, label, disabled, busy }: { checked: boolean; onChange: (next: boolean) => void; label: string; disabled?: boolean; busy?: boolean }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      aria-busy={busy}
      disabled={disabled || busy}
      onClick={() => onChange(!checked)}
      className={clsx(
        "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors disabled:cursor-not-allowed disabled:opacity-60",
        checked ? "border-sign-green-deep bg-sign-green" : "border-asphalt-300 bg-asphalt-300",
      )}
    >
      <span className={clsx("inline-block h-[18px] w-[18px] rounded-full bg-white shadow transition-transform", checked ? "translate-x-[22px]" : "translate-x-[2px]")} />
    </button>
  );
}

export function Field({ label, htmlFor, error, hint, children, className }: { label: string; htmlFor: string; error?: string | null; hint?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={className}>
      <label htmlFor={htmlFor} className="label">
        {label}
      </label>
      {children}
      {error ? (
        <p id={`${htmlFor}-error`} role="alert" className="mt-1.5 text-[12.5px] font-medium text-sign-red-deep">
          {error}
        </p>
      ) : hint ? (
        <p id={`${htmlFor}-hint`} className="mt-1.5 text-[12px] text-ink-3">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function Pagination({ page, pageSize, total, onPage, busy }: { page: number; pageSize: number; total: number; onPage: (p: number) => void; busy?: boolean }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  return (
    <nav className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-5" aria-label="Phân trang">
      <p className="text-[12.5px] text-ink-3" aria-live="polite">
        Hiển thị <span className="num font-medium text-ink">{fmtInt(from)}–{fmtInt(to)}</span> trong <span className="num font-medium text-ink">{fmtInt(total)}</span>
      </p>
      <div className="flex items-center gap-2">
        <button type="button" className="btn-secondary btn-sm" disabled={page <= 1 || busy} onClick={() => onPage(page - 1)}>
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          Trước
        </button>
        <span className="num min-w-[64px] text-center text-[12.5px] text-ink-2">
          Trang {page}/{pages}
        </span>
        <button type="button" className="btn-secondary btn-sm" disabled={page >= pages || busy} onClick={() => onPage(page + 1)}>
          Sau
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </nav>
  );
}

// ---- hộp thoại -----------------------------------------------------------------

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

export function Modal({
  open,
  onClose,
  title,
  children,
  footer,
  size = "md",
  description,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  footer?: ReactNode;
  size?: "sm" | "md" | "lg" | "xl";
  description?: string;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    const opener = document.activeElement as HTMLElement | null;
    const panel = panelRef.current;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    // focus vào hộp thoại (nút đóng nằm đầu tiên nên ưu tiên phần tử có data-autofocus)
    const target = panel?.querySelector<HTMLElement>("[data-autofocus]") ?? panel;
    target?.focus();

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onCloseRef.current();
        return;
      }
      if (e.key !== "Tab" || !panel) return;
      const els = Array.from(panel.querySelectorAll<HTMLElement>(FOCUSABLE)).filter((el) => el.offsetParent !== null);
      if (els.length === 0) {
        e.preventDefault();
        return;
      }
      const first = els[0]!;
      const last = els[els.length - 1]!;
      const active = document.activeElement;
      if (e.shiftKey && (active === first || active === panel)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("keydown", onKey, true);
      document.body.style.overflow = prevOverflow;
      opener?.focus?.();
    };
  }, [open]);

  if (!open) return null;
  const widths = { sm: "max-w-md", md: "max-w-xl", lg: "max-w-3xl", xl: "max-w-6xl" } as const;
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:p-4">
      <div className="absolute inset-0 animate-fade-in bg-asphalt-950/60 backdrop-blur-[2px]" onClick={onClose} aria-hidden="true" />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? `${titleId}-desc` : undefined}
        tabIndex={-1}
        className={clsx("relative flex max-h-[94vh] w-full animate-fade-up flex-col overflow-hidden rounded-t-2xl bg-white shadow-modal outline-none sm:rounded-2xl", widths[size])}
      >
        <div className="flex items-start justify-between gap-4 border-b border-paper-line px-4 py-3 sm:px-5">
          <div className="min-w-0">
            <h2 id={titleId} className="text-base leading-6">
              {title}
            </h2>
            {description && (
              <p id={`${titleId}-desc`} className="mt-0.5 text-[13px] text-ink-3">
                {description}
              </p>
            )}
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng hộp thoại" className="btn-ghost btn-sm -mr-1.5 !px-1.5">
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>
        <div className="scroll-thin min-h-0 flex-1 overflow-y-auto">{children}</div>
        {footer && <div className="flex flex-wrap items-center justify-end gap-2 border-t border-paper-line bg-paper-soft px-4 py-3 sm:px-5">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}

export function ConfirmDialog({
  open,
  title,
  children,
  confirmLabel = "Xác nhận",
  danger,
  busy,
  error,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  children?: ReactNode;
  confirmLabel?: string;
  danger?: boolean;
  busy?: boolean;
  error?: unknown;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <Modal
      open={open}
      onClose={busy ? () => undefined : onCancel}
      title={title}
      size="sm"
      footer={
        <>
          <button type="button" className="btn-secondary" onClick={onCancel} disabled={busy} data-autofocus>
            Huỷ
          </button>
          <button type="button" className={danger ? "btn-danger" : "btn-primary"} onClick={onConfirm} disabled={busy} aria-busy={busy}>
            {busy && <Spinner label="" />}
            {confirmLabel}
          </button>
        </>
      }
    >
      <div className="space-y-3 px-4 py-4 text-[13.5px] leading-relaxed text-ink-2 sm:px-5">
        {children}
        {error ? <Callout tone="error">{errorMessage(error)}</Callout> : null}
      </div>
    </Modal>
  );
}

// ---- thẻ số liệu ---------------------------------------------------------------

export function StatTile({ label, value, unit, hint, tone, icon }: { label: string; value: ReactNode; unit?: string; hint?: ReactNode; tone?: "blue" | "amber" | "green" | "red" | "neutral"; icon?: ReactNode }) {
  const bar = { blue: "bg-sign-blue", amber: "bg-sign-amber", green: "bg-sign-green", red: "bg-sign-red", neutral: "bg-asphalt-400" }[tone ?? "neutral"];
  return (
    <div className="card relative overflow-hidden px-4 pb-3.5 pt-3">
      <span className={clsx("absolute inset-x-0 top-0 h-[3px]", bar)} aria-hidden="true" />
      <div className="flex items-center justify-between gap-2">
        <p className="eyebrow">{label}</p>
        {icon && <span className="text-ink-4" aria-hidden="true">{icon}</span>}
      </div>
      <p className="mt-1.5 flex items-baseline gap-1.5">
        <span className="text-[26px] font-semibold leading-8 tracking-tight text-ink">{value}</span>
        {unit && <span className="text-[13px] font-medium text-ink-3">{unit}</span>}
      </p>
      {hint && <p className="mt-1 text-[12px] leading-snug text-ink-3">{hint}</p>}
    </div>
  );
}
