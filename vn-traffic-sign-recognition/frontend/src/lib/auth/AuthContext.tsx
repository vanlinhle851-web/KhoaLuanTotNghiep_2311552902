import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { getToken, isApiError, setToken, setUnauthorizedHandler } from "@/lib/api/client";
import { api } from "@/lib/api/endpoints";
import type { TokenOut, User } from "@/lib/api/types";

type Status = "loading" | "authed" | "guest";

interface AuthValue {
  status: Status;
  user: User | null;
  isAdmin: boolean;
  /** Lý do phiên vừa kết thúc (hiển thị ở trang đăng nhập). */
  notice: string | null;
  /** Không xác minh được phiên vì lỗi mạng/máy chủ (khác với phiên không hợp lệ). */
  bootError: string | null;
  retryBoot: () => void;
  signIn: (t: TokenOut) => void;
  signOut: (notice?: string) => void;
  clearNotice: () => void;
}

const Ctx = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<Status>(getToken() ? "loading" : "guest");
  const [user, setUser] = useState<User | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);
  const [bootTick, setBootTick] = useState(0);
  const statusRef = useRef(status);
  statusRef.current = status;

  const signOut = useCallback(
    (why?: string) => {
      setToken(null);
      setUser(null);
      setStatus("guest");
      setNotice(why ?? null);
      // Xoá mọi dữ liệu đã cache của phiên cũ, chỉ giữ danh mục công khai.
      qc.removeQueries({ predicate: (q) => q.queryKey[0] !== "signs" });
    },
    [qc],
  );

  const signIn = useCallback(
    (t: TokenOut) => {
      setToken(t.access_token);
      qc.removeQueries({ predicate: (q) => q.queryKey[0] !== "signs" });
      setUser(t.user);
      setNotice(null);
      setBootError(null);
      setStatus("authed");
    },
    [qc],
  );

  // Server trả 401 cho một yêu cầu đã gắn token → phiên hết hạn / tài khoản bị khoá.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (statusRef.current !== "guest") signOut("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
    });
    return () => setUnauthorizedHandler(null);
  }, [signOut]);

  // Khôi phục phiên từ token đã lưu: vai trò luôn lấy từ GET /auth/me (server quyết định).
  useEffect(() => {
    if (!getToken()) return;
    const ctrl = new AbortController();
    setBootError(null);
    api
      .me(ctrl.signal)
      .then((u) => {
        setUser(u);
        setStatus("authed");
      })
      .catch((e: unknown) => {
        if (ctrl.signal.aborted) return;
        if (isApiError(e) && e.status === 401) return; // handler 401 đã đăng xuất
        setBootError(isApiError(e) ? e.message : "Không xác minh được phiên đăng nhập");
      });
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bootTick]);

  const value = useMemo<AuthValue>(
    () => ({
      status,
      user,
      isAdmin: user?.role === "admin",
      notice,
      bootError,
      retryBoot: () => setBootTick((n) => n + 1),
      signIn,
      signOut,
      clearNotice: () => setNotice(null),
    }),
    [status, user, notice, bootError, signIn, signOut],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthValue {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth phải dùng bên trong <AuthProvider>");
  return v;
}
