import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { LoadingBlock } from "@/components/ui";
import { AppShell } from "./AppShell";
import { GuestOnly, NotFoundPage, RequireAdmin, RequireAuth } from "./guards";

const LoginPage = lazy(() => import("@/features/auth/AuthPages").then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import("@/features/auth/AuthPages").then((m) => ({ default: m.RegisterPage })));
const DetectPage = lazy(() => import("@/features/detect/DetectPage"));
const ComparePage = lazy(() => import("@/features/compare/ComparePage"));
const RealtimePage = lazy(() => import("@/features/realtime/RealtimePage"));
const ExperimentsPage = lazy(() => import("@/features/experiments/ExperimentsPage"));
const CatalogPage = lazy(() => import("@/features/catalog/CatalogPage"));
const HistoryPage = lazy(() => import("@/features/history/HistoryPage"));
const StatsPage = lazy(() => import("@/features/stats/StatsPage"));
const AdminPage = lazy(() => import("@/features/admin/AdminPage"));

export function App() {
  return (
    <Suspense fallback={<LoadingBlock className="min-h-screen" label="Đang tải giao diện…" />}>
      <Routes>
        <Route element={<GuestOnly />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route element={<AppShell />}>
          {/* Công khai: danh mục biển báo */}
          <Route path="/catalog" element={<CatalogPage />} />

          <Route element={<RequireAuth />}>
            <Route path="/" element={<Navigate to="/detect" replace />} />
            <Route path="/detect" element={<DetectPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/realtime" element={<RealtimePage />} />
            <Route path="/experiments" element={<ExperimentsPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route element={<RequireAdmin />}>
              <Route path="/admin" element={<AdminPage />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
