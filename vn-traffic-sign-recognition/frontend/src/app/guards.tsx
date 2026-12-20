/** Route guard theo phiên và vai trò. UI chặn cho tiện — server vẫn là nơi quyết định (401/403). */
import { Compass, ShieldOff } from "lucide-react";
import { Link, Navigate, Outlet, useLocation } from "react-router-dom";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/ui";
import { useAuth } from "@/lib/auth/AuthContext";

function BootState() {
  const { bootError, retryBoot, signOut } = useAuth();
  if (bootError) {
    return (
      <div className="card mx-auto mt-10 max-w-lg">
        <ErrorState error={new Error(bootError)} title="Không xác minh được phiên đăng nhập" onRetry={retryBoot} />
        <div className="border-t border-paper-line px-5 py-3 text-center">
          <button type="button" className="btn-ghost btn-sm" onClick={() => signOut()}>
            Đăng xuất và đăng nhập lại
          </button>
        </div>
      </div>
    );
  }
  return <LoadingBlock className="min-h-[50vh]" label="Đang kiểm tra phiên đăng nhập…" />;
}

export function RequireAuth() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "loading") return <BootState />;
  if (status === "guest") return <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
  return <Outlet />;
}

export function RequireAdmin() {
  const { isAdmin } = useAuth();
  if (!isAdmin) return <ForbiddenPage />;
  return <Outlet />;
}

/** Trang đăng nhập/đăng ký: đã có phiên thì về nơi định tới. */
export function GuestOnly() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "loading") return <BootState />;
  if (status === "authed") {
    const from = (location.state as { from?: string } | null)?.from;
    // Chỉ đường dẫn nội bộ: chặn "//host" và dấu "\" (kể cả %5C) — mẫu open redirect GHSA-x8j4-g9rr-8j87 của react-router 6
    const safe = !!from && from.startsWith("/") && !from.startsWith("//") && !/\\|%5c/i.test(from);
    return <Navigate to={safe ? from : "/detect"} replace />;
  }
  return <Outlet />;
}

export function ForbiddenPage() {
  return (
    <div className="card mx-auto mt-6 max-w-xl" data-testid="forbidden">
      <EmptyState
        title="Bạn không có quyền truy cập trang này"
        icon={<ShieldOff className="h-5 w-5" />}
        action={
          <Link to="/detect" className="btn-primary">
            Về trang Nhận diện
          </Link>
        }
      >
        Trang Quản trị chỉ dành cho tài khoản có vai trò quản trị viên. Nếu bạn cần quyền này, hãy liên hệ quản trị viên hệ thống.
      </EmptyState>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="card mx-auto mt-6 max-w-xl">
      <EmptyState
        title="Không tìm thấy trang"
        icon={<Compass className="h-5 w-5" />}
        action={
          <Link to="/" className="btn-primary">
            Về trang chính
          </Link>
        }
      >
        Đường dẫn này không tồn tại trong hệ thống VN-TSR.
      </EmptyState>
    </div>
  );
}
