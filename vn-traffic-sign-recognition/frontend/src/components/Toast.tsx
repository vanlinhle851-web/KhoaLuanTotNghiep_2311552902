import clsx from "clsx";
import { AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from "react";

type ToastTone = "success" | "error" | "info";
interface ToastItem {
  id: number;
  tone: ToastTone;
  message: string;
  action?: ReactNode;
}

interface ToastApi {
  success: (message: string, action?: ReactNode) => void;
  error: (message: string) => void;
  info: (message: string) => void;
}

const Ctx = createContext<ToastApi | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const seq = useRef(0);

  const dismiss = useCallback((id: number) => setItems((xs) => xs.filter((x) => x.id !== id)), []);
  const push = useCallback(
    (tone: ToastTone, message: string, action?: ReactNode) => {
      const id = ++seq.current;
      setItems((xs) => [...xs.slice(-3), { id, tone, message, action }]);
      window.setTimeout(() => dismiss(id), tone === "error" ? 7000 : 4500);
    },
    [dismiss],
  );

  const api = useMemo<ToastApi>(
    () => ({
      success: (m, a) => push("success", m, a),
      error: (m) => push("error", m),
      info: (m) => push("info", m),
    }),
    [push],
  );

  return (
    <Ctx.Provider value={api}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-0 z-[60] flex flex-col items-center gap-2 p-4 sm:items-end" aria-live="polite" aria-atomic="false">
        {items.map((t) => (
          <div
            key={t.id}
            role={t.tone === "error" ? "alert" : "status"}
            className={clsx(
              "pointer-events-auto flex w-full max-w-sm animate-fade-up items-start gap-3 rounded-xl border bg-asphalt-900 py-3 pl-3.5 pr-2 text-[13px] leading-relaxed text-white shadow-lift",
              t.tone === "error" ? "border-sign-red" : t.tone === "success" ? "border-sign-green" : "border-asphalt-600",
            )}
          >
            <span className="mt-0.5 shrink-0" aria-hidden="true">
              {t.tone === "success" ? <CheckCircle2 className="h-[18px] w-[18px] text-[#47CD89]" /> : t.tone === "error" ? <AlertTriangle className="h-[18px] w-[18px] text-[#F97066]" /> : <Info className="h-[18px] w-[18px] text-[#84CAFF]" />}
            </span>
            <div className="min-w-0 flex-1">
              <p>{t.message}</p>
              {t.action && <div className="mt-1.5">{t.action}</div>}
            </div>
            <button type="button" onClick={() => dismiss(t.id)} aria-label="Đóng thông báo" className="rounded-md p-1 text-asphalt-300 hover:bg-asphalt-700 hover:text-white">
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

export function useToast(): ToastApi {
  const v = useContext(Ctx);
  if (!v) throw new Error("useToast phải dùng bên trong <ToastProvider>");
  return v;
}
