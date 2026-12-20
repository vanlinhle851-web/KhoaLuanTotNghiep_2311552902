/** Khung ứng dụng: thanh điều hướng "mặt đường" bên trái (ngăn kéo trên màn nhỏ) + header người dùng. */
import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { BarChart3, Columns3, FlaskConical, History, LogIn, LogOut, Menu, ScanSearch, Settings2, Signpost, Video, X, type LucideIcon } from "lucide-react";
import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { http, isApiError } from "@/lib/api/client";
import type { Health } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { Badge, LoadingBlock } from "@/components/ui";

interface NavItem {
  to: string;
  label: string;
  marker: string;
  icon: LucideIcon;
  access: "public" | "user" | "admin";
}

const NAV: { section: string; items: NavItem[] }[] = [
  {
    section: "Vận hành",
    items: [
      { to: "/detect", label: "Nhận diện ảnh", marker: "01", icon: ScanSearch, access: "user" },
      { to: "/compare", label: "So sánh kiến trúc", marker: "02", icon: Columns3, access: "user" },
      { to: "/realtime", label: "Thời gian thực", marker: "03", icon: Video, access: "user" },
    ],
  },
  {
    section: "Nghiên cứu",
    items: [
      { to: "/experiments", label: "Kết quả nghiên cứu", marker: "04", icon: FlaskConical, access: "user" },
      { to: "/catalog", label: "Danh mục biển báo", marker: "05", icon: Signpost, access: "public" },
    ],
  },
  {
    section: "Dữ liệu",
    items: [
      { to: "/history", label: "Lịch sử", marker: "06", icon: History, access: "user" },
      { to: "/stats", label: "Thống kê", marker: "07", icon: BarChart3, access: "user" },
    ],
  },
  {
    section: "Hệ thống",
    items: [{ to: "/admin", label: "Quản trị", marker: "08", icon: Settings2, access: "admin" }],
  },
];

export function BrandMark({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className="shrink-0">
      <rect width="64" height="64" rx="14" fill="#1D232B" />
      <path d="M32 11 L55 50 H9 Z" fill="#FDB022" stroke="#D92D20" strokeWidth="5" strokeLinejoin="round" />
      <rect x="29.5" y="25" width="5" height="13" rx="2.5" fill="#14181E" />
      <circle cx="32" cy="43.5" r="3" fill="#14181E" />
    </svg>
  );
}

function ApiStatus() {
  const { data, isError, isPending, error } = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => http.get<Health>("/health", { signal }),
    refetchInterval: 30_000,
    retry: false,
    staleTime: 10_000,
  });
  const ok = !!data && data.status === "ok";
  const device = data?.device ? (data.device === "cpu" ? "CPU" : /^\d+$/.test(data.device) || data.device.startsWith("cuda") ? "GPU" : data.device) : null;
  return (
    <div className="flex items-center gap-2.5 rounded-lg border border-asphalt-700 bg-asphalt-800/70 px-3 py-2" role="status" aria-live="polite">
      <span className={clsx("h-2 w-2 shrink-0 rounded-full", isPending ? "bg-asphalt-400" : ok ? "bg-[#47CD89]" : "bg-[#F97066]")} aria-hidden="true" />
      <div className="min-w-0 text-[11.5px] leading-tight">
        <p className="font-semibold text-white">{isPending ? "Đang kiểm tra máy chủ…" : ok ? "Máy chủ sẵn sàng" : isApiError(error) && error.status === 503 ? "Máy chủ chưa sẵn sàng" : "Mất kết nối máy chủ"}</p>
        {ok && (
          <p className="num mt-0.5 truncate text-asphalt-300">
            API v{data.version} · {data.models} model{device ? ` · ${device}` : ""}
          </p>
        )}
        {isError && <p className="mt-0.5 text-asphalt-300">Tự kiểm tra lại sau 30 giây</p>}
      </div>
    </div>
  );
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user, isAdmin } = useAuth();
  const visible = (i: NavItem) => i.access === "public" || (i.access === "user" && !!user) || (i.access === "admin" && isAdmin);
  return (
    <div className="relative flex h-full flex-col bg-asphalt-900 text-asphalt-300">
      {/* vạch sơn phân làn chạy dọc mép trái */}
      <span className="lane-dash pointer-events-none absolute inset-y-0 left-0 w-[3px] opacity-25" aria-hidden="true" />
      <Link to={user ? "/detect" : "/catalog"} onClick={onNavigate} className="flex items-center gap-3 px-5 pb-4 pt-5">
        <BrandMark />
        <span className="min-w-0">
          <span className="block text-[17px] font-bold leading-5 tracking-tight text-white">VN-TSR</span>
          <span className="mt-0.5 block text-[11px] leading-tight text-asphalt-400">Nhận diện biển báo giao thông</span>
        </span>
      </Link>

      <nav className="scroll-thin flex-1 overflow-y-auto px-3 pb-4" aria-label="Điều hướng chính">
        {NAV.map((sec) => {
          const items = sec.items.filter(visible);
          if (items.length === 0) return null;
          return (
            <div key={sec.section} className="mt-4 first:mt-1">
              <p className="px-2 pb-1.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-asphalt-500">{sec.section}</p>
              <ul className="space-y-0.5">
                {items.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        clsx(
                          "group relative flex min-h-[42px] items-center gap-3 rounded-lg px-2.5 text-[13.5px] font-medium transition-colors",
                          isActive ? "bg-asphalt-700 text-white" : "text-asphalt-300 hover:bg-asphalt-800 hover:text-white",
                        )
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <span className={clsx("absolute -left-3 top-1/2 h-6 w-[3px] -translate-y-1/2 rounded-r bg-lane transition-opacity", isActive ? "opacity-100" : "opacity-0")} aria-hidden="true" />
                          <item.icon className={clsx("h-[18px] w-[18px] shrink-0", isActive ? "text-lane" : "text-asphalt-400 group-hover:text-asphalt-300")} aria-hidden="true" />
                          <span className="min-w-0 flex-1 truncate">{item.label}</span>
                          <span className={clsx("num text-[10.5px]", isActive ? "text-asphalt-300" : "text-asphalt-500")} aria-hidden="true">
                            {item.marker}
                          </span>
                        </>
                      )}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
        {!user && (
          <div className="mx-1 mt-5 rounded-lg border border-asphalt-700 bg-asphalt-800/60 p-3 text-[12px] leading-relaxed text-asphalt-300">
            <p>Đăng nhập để nhận diện ảnh, so sánh model và xem kết quả nghiên cứu.</p>
            <Link to="/login" onClick={onNavigate} className="mt-2.5 inline-flex min-h-[34px] items-center gap-1.5 rounded-md bg-lane px-3 text-[12.5px] font-semibold text-asphalt-950 hover:bg-[#FEC84B]">
              <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
              Đăng nhập
            </Link>
          </div>
        )}
      </nav>

      <div className="space-y-2 border-t border-asphalt-800 p-3">
        <ApiStatus />
        <p className="px-1 text-[10.5px] leading-snug text-asphalt-500">Khóa luận tốt nghiệp · So sánh và tối ưu đa kiến trúc Deep Learning</p>
      </div>
    </div>
  );
}

const SOURCES: { label: string; href: string; license: string; licenseHref: string }[] = [
  { label: "Dữ liệu Vietnamese Traffic Signs (VNTS, tác giả maitam, Kaggle)", href: "https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs", license: "CC BY-SA 4.0", licenseHref: "https://creativecommons.org/licenses/by-sa/4.0/deed.en" },
  { label: "Ultralytics YOLO (huấn luyện + suy luận YOLOv8 / YOLO11 / RT-DETR)", href: "https://github.com/ultralytics/ultralytics", license: "AGPL-3.0", licenseHref: "https://www.ultralytics.com/license" },
  { label: "PyTorch · torchvision (Faster R-CNN)", href: "https://github.com/pytorch/vision", license: "BSD-3-Clause", licenseHref: "https://github.com/pytorch/vision/blob/main/LICENSE" },
];

/** NFR-013: ghi nguồn dữ liệu, thư viện model và giấy phép ở mọi trang. Model tham chiếu bên thứ ba ghi nguồn ở bảng kết quả. */
function Attribution() {
  return (
    <footer className="mt-12 border-t border-paper-line pt-4 text-[11.5px] leading-relaxed text-ink-3" data-testid="attribution">
      <p className="font-semibold text-ink-2">Nguồn và giấy phép</p>
      <ul className="mt-1 space-y-0.5">
        {SOURCES.map((s) => (
          <li key={s.href}>
            <a href={s.href} target="_blank" rel="noreferrer noopener" className="underline-offset-2 hover:text-ink hover:underline">{s.label}</a>
            {" — "}
            <a href={s.licenseHref} target="_blank" rel="noreferrer noopener" className="font-medium underline-offset-2 hover:text-ink hover:underline">{s.license}</a>
          </li>
        ))}
        <li>Model tham chiếu của bên thứ ba (nếu có) ghi tác giả và nguồn ở trang Kết quả nghiên cứu; số đo của chúng không so sánh công bằng.</li>
      </ul>
      <p className="mt-1.5">Ảnh minh hoạ và nhãn biển báo thuộc bộ dữ liệu VNTS; mọi bản phân phối lại dữ liệu phải giữ ghi công và giấy phép CC BY-SA 4.0.</p>
    </footer>
  );
}

export function AppShell() {
  const { user, signOut, status } = useAuth();
  const [drawer, setDrawer] = useState(false);
  const location = useLocation();

  useEffect(() => setDrawer(false), [location.pathname]);
  useEffect(() => {
    if (!drawer) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setDrawer(false);
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [drawer]);

  return (
    <div className="min-h-screen lg:pl-[252px]">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[70] focus:rounded-lg focus:bg-white focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:shadow-lift">
        Bỏ qua điều hướng, tới nội dung chính
      </a>

      {/* thanh bên cố định (màn lớn) */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[252px] lg:block">
        <Sidebar />
      </aside>

      {/* ngăn kéo (màn nhỏ) */}
      {drawer && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 animate-fade-in bg-asphalt-950/60" onClick={() => setDrawer(false)} aria-hidden="true" />
          <aside id="mobile-nav" className="absolute inset-y-0 left-0 w-[272px] max-w-[86vw] shadow-modal" aria-label="Điều hướng">
            <Sidebar onNavigate={() => setDrawer(false)} />
            <button type="button" onClick={() => setDrawer(false)} aria-label="Đóng điều hướng" className="absolute right-2 top-4 rounded-md p-2 text-asphalt-300 hover:bg-asphalt-700 hover:text-white">
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </aside>
        </div>
      )}

      <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-paper-line bg-paper/90 px-3 backdrop-blur sm:px-5 lg:px-7">
        <button type="button" className="btn-ghost btn-sm !min-h-[40px] !px-2 lg:hidden" onClick={() => setDrawer(true)} aria-label="Mở điều hướng" aria-expanded={drawer} aria-controls="mobile-nav">
          <Menu className="h-5 w-5" aria-hidden="true" />
        </button>
        <Link to={user ? "/detect" : "/catalog"} className="flex items-center gap-2 lg:hidden" aria-label="VN-TSR – về trang chính">
          <BrandMark size={28} />
          <span className="text-[15px] font-bold tracking-tight">VN-TSR</span>
        </Link>
        <p className="hidden min-w-0 truncate text-[12.5px] text-ink-3 lg:block">Hệ thống nhận diện biển báo giao thông Việt Nam · so sánh và tối ưu đa kiến trúc Deep Learning</p>
        <div className="ml-auto flex items-center gap-2 sm:gap-3">
          {user ? (
            <>
              <div className="flex min-w-0 items-center gap-2.5" data-testid="user-chip">
                <span className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-full bg-asphalt-800 text-[12px] font-semibold uppercase text-white xs:flex" aria-hidden="true">
                  {(user.full_name || user.username).trim().charAt(0)}
                </span>
                <span className="min-w-0 leading-tight">
                  <span className="block max-w-[38vw] truncate text-[13px] font-semibold text-ink sm:max-w-[220px]">{user.full_name || user.username}</span>
                  <span className="flex items-center gap-1.5 text-[11px] text-ink-3">
                    <span className="num hidden truncate sm:inline">@{user.username}</span>
                    <Badge tone={user.role === "admin" ? "dark" : "neutral"} className="!py-0 !text-[10px]">
                      {user.role === "admin" ? "Quản trị viên" : "Người dùng"}
                    </Badge>
                  </span>
                </span>
              </div>
              <button type="button" className="btn-secondary btn-sm !min-h-[36px]" onClick={() => signOut()} aria-label="Đăng xuất">
                <LogOut className="h-4 w-4" aria-hidden="true" />
                <span className="hidden sm:inline">Đăng xuất</span>
              </button>
            </>
          ) : status === "guest" ? (
            <Link to="/login" state={{ from: `${location.pathname}${location.search}` }} className="btn-primary btn-sm !min-h-[36px]">
              <LogIn className="h-4 w-4" aria-hidden="true" />
              Đăng nhập
            </Link>
          ) : null}
        </div>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[1480px] px-3 pb-16 pt-5 outline-none sm:px-5 lg:px-7">
        <Suspense fallback={<LoadingBlock className="min-h-[50vh]" label="Đang tải trang…" />}>
          <Outlet />
        </Suspense>
        <Attribution />
      </main>
    </div>
  );
}
