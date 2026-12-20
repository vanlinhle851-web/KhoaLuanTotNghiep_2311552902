/** Đăng nhập / Đăng ký. Validate phía client phản chiếu luật server (BR-IAM-01/02) — server vẫn quyết định. */
import { useMutation } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowRight, Eye, EyeOff, Signpost } from "lucide-react";
import { useRef, useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { z } from "zod";
import { BrandMark } from "@/app/AppShell";
import { GroupGlyph } from "@/components/signs";
import { Callout, Field, Spinner } from "@/components/ui";
import { isApiError } from "@/lib/api/client";
import { api } from "@/lib/api/endpoints";
import { useAuth } from "@/lib/auth/AuthContext";
import { useCatalog, useDocumentTitle } from "@/lib/hooks";

// ---- schema (phản chiếu backend/app/schemas.py) ----------------------------------

const loginSchema = z.object({
  username: z.string().trim().min(1, "Nhập tên đăng nhập"),
  password: z.string().min(1, "Nhập mật khẩu"),
});

const registerSchema = z
  .object({
    username: z
      .string()
      .trim()
      .min(3, "Tên đăng nhập cần ít nhất 3 ký tự")
      .max(50, "Tên đăng nhập tối đa 50 ký tự")
      .regex(/^[A-Za-z0-9_.-]+$/, "Chỉ dùng chữ không dấu, số và các ký tự _ . -"), // BR-IAM-01
    full_name: z.string().trim().max(100, "Họ tên tối đa 100 ký tự"),
    password: z
      .string()
      .min(8, "Mật khẩu cần ít nhất 8 ký tự")
      .max(72, "Mật khẩu tối đa 72 ký tự")
      .refine((v) => /\p{L}/u.test(v) && /\d/.test(v), "Mật khẩu phải có cả chữ và số"), // BR-IAM-02
    confirm: z.string(),
  })
  .refine((v) => v.password === v.confirm, { path: ["confirm"], message: "Mật khẩu nhập lại không khớp" });

type Errors = Record<string, string>;

function zodErrors(err: z.ZodError): Errors {
  const out: Errors = {};
  for (const issue of err.issues) {
    const key = String(issue.path[0] ?? "_");
    if (!out[key]) out[key] = issue.message;
  }
  return out;
}

/** Thông báo validate của server (pydantic, tiếng Anh) → tiếng Việt cho các trường đã biết. */
function serverFieldMessage(field: string, message: string): string {
  if (/at least (\d+) characters/.test(message)) return `${field === "password" ? "Mật khẩu" : "Giá trị"} cần ít nhất ${/at least (\d+)/.exec(message)?.[1]} ký tự`;
  if (/at most (\d+) characters/.test(message)) return `Tối đa ${/at most (\d+)/.exec(message)?.[1]} ký tự`;
  if (/should match pattern/.test(message)) return "Chỉ dùng chữ không dấu, số và các ký tự _ . -";
  return message.replace(/^Value error,\s*/i, "");
}

function focusFirstInvalid(form: HTMLFormElement | null, errors: Errors) {
  const first = Object.keys(errors)[0];
  if (first) form?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus();
}

// ---- khung trang -------------------------------------------------------------------

/** Dải ảnh minh hoạ các lớp biển thật trong bộ dữ liệu (ảnh tĩnh công khai /reports/signs). */
function SignMosaic() {
  const { data } = useCatalog();
  const picks = (data?.items ?? []).filter((_, i) => i % 3 === 0).slice(0, 15);
  if (picks.length === 0) return null;
  return (
    <ul className="grid grid-cols-5 gap-2.5" aria-label="Một số lớp biển báo trong bộ dữ liệu">
      {picks.map((s, i) => (
        <li key={s.id} className="animate-fade-up" style={{ animationDelay: `${120 + i * 35}ms` }}>
          <img
            src={`/reports/signs/${s.id}.jpg`}
            alt={`${s.code} – ${s.name_vi}`}
            title={`${s.code} – ${s.name_vi}`}
            loading="lazy"
            className="aspect-square w-full rounded-lg border border-asphalt-600 object-cover opacity-90"
            onError={(e) => (e.currentTarget.style.visibility = "hidden")}
          />
        </li>
      ))}
    </ul>
  );
}

function AuthLayout({ title, subtitle, children, footer }: { title: string; subtitle: string; children: ReactNode; footer: ReactNode }) {
  const { data } = useCatalog();
  return (
    <div className="grid min-h-screen lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      {/* mặt đường: giới thiệu hệ thống */}
      <aside className="relative hidden overflow-hidden bg-asphalt-900 text-white lg:flex lg:flex-col lg:justify-between lg:p-12 xl:p-16">
        <span className="lane-dash absolute inset-y-0 left-8 w-1 opacity-30" aria-hidden="true" />
        <div className="relative flex items-center gap-3 pl-6">
          <BrandMark size={40} />
          <span className="text-xl font-bold tracking-tight">VN-TSR</span>
        </div>
        <div className="relative max-w-xl pl-6">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-lane">Khóa luận tốt nghiệp</p>
          <h2 className="mt-3 text-[34px] font-bold leading-[1.15] tracking-tight text-white xl:text-[40px]">
            Nhận diện biển báo giao thông Việt Nam
          </h2>
          <p className="mt-4 text-[15px] leading-relaxed text-asphalt-300">
            So sánh và tối ưu đa kiến trúc Deep Learning trên cùng một bộ dữ liệu: nhận diện ảnh, đối chiếu model cạnh nhau, chạy thời gian thực và xem toàn bộ số liệu thực nghiệm.
          </p>
          <div className="mt-8">
            <SignMosaic />
          </div>
          {data && (
            <ul className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-[12.5px] text-asphalt-300">
              {data.groups.map((g) => (
                <li key={g.group} className="inline-flex items-center gap-1.5">
                  <GroupGlyph group={g.group} color={g.color} />
                  {g.group_name} <span className="num text-asphalt-400">· {g.count}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <p className="relative pl-6 text-[12px] text-asphalt-400">
          Danh mục {data ? `${data.total} lớp biển` : "biển báo"} xem được không cần đăng nhập —{" "}
          <Link to="/catalog" className="font-semibold text-lane underline-offset-2 hover:underline">
            mở danh mục
          </Link>
        </p>
      </aside>

      <main className="flex flex-col items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-[400px] animate-fade-up">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <BrandMark size={40} />
            <div>
              <p className="text-lg font-bold leading-5 tracking-tight">VN-TSR</p>
              <p className="text-[12px] text-ink-3">Nhận diện biển báo giao thông Việt Nam</p>
            </div>
          </div>
          <h1 className="text-[26px] leading-8">{title}</h1>
          <p className="mt-1.5 text-[13.5px] text-ink-3">{subtitle}</p>
          <div className="mt-6">{children}</div>
          <div className="mt-6 text-[13.5px] text-ink-2">{footer}</div>
          <Link to="/catalog" className="mt-8 inline-flex items-center gap-2 text-[13px] font-medium text-ink-3 hover:text-ink lg:hidden">
            <Signpost className="h-4 w-4" aria-hidden="true" />
            Xem danh mục biển báo (không cần đăng nhập)
          </Link>
        </div>
      </main>
    </div>
  );
}

function PasswordInput({ id, name, value, onChange, invalid, autoComplete, describedBy }: { id: string; name: string; value: string; onChange: (v: string) => void; invalid: boolean; autoComplete: string; describedBy?: string }) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <input
        id={id}
        name={name}
        type={show ? "text" : "password"}
        value={value}
        autoComplete={autoComplete}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={invalid}
        aria-describedby={describedBy}
        className={clsx("input pr-11", invalid && "input-invalid")}
      />
      <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"} aria-pressed={show} className="absolute right-1 top-1/2 flex h-8 w-9 -translate-y-1/2 items-center justify-center rounded-md text-ink-3 hover:text-ink">
        {show ? <EyeOff className="h-4 w-4" aria-hidden="true" /> : <Eye className="h-4 w-4" aria-hidden="true" />}
      </button>
    </div>
  );
}

// ---- Đăng nhập ---------------------------------------------------------------------

export function LoginPage() {
  useDocumentTitle("Đăng nhập");
  const { signIn, notice } = useAuth();
  const location = useLocation();
  const formRef = useRef<HTMLFormElement>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Errors>({});

  const mutation = useMutation({
    mutationFn: (v: { username: string; password: string }) => api.login(v.username, v.password),
    onSuccess: (t) => signIn(t), // GuestOnly sẽ chuyển tới trang đích (state.from) hoặc /detect
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (mutation.isPending) return;
    const parsed = loginSchema.safeParse({ username, password });
    if (!parsed.success) {
      const errs = zodErrors(parsed.error);
      setErrors(errs);
      focusFirstInvalid(formRef.current, errs);
      return;
    }
    setErrors({});
    mutation.mutate(parsed.data);
  };

  return (
    <AuthLayout
      title="Đăng nhập"
      subtitle="Dùng tài khoản được cấp để vào bảng điều khiển."
      footer={
        <>
          Chưa có tài khoản?{" "}
          <Link to="/register" state={location.state} className="font-semibold text-sign-blue-deep underline-offset-2 hover:underline">
            Đăng ký
          </Link>
        </>
      }
    >
      <form ref={formRef} onSubmit={submit} noValidate className="space-y-4" aria-label="Biểu mẫu đăng nhập">
        {notice && !mutation.isError && <Callout tone="warn">{notice}</Callout>}
        {mutation.isError && (
          <Callout tone="error" title="Đăng nhập không thành công">
            {isApiError(mutation.error) ? mutation.error.message : "Đã xảy ra lỗi không xác định"}
          </Callout>
        )}
        <Field label="Tên đăng nhập" htmlFor="login-username" error={errors.username}>
          <input
            id="login-username"
            name="username"
            className={clsx("input", errors.username && "input-invalid")}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            autoFocus
            aria-invalid={!!errors.username}
            aria-describedby={errors.username ? "login-username-error" : undefined}
          />
        </Field>
        <Field label="Mật khẩu" htmlFor="login-password" error={errors.password}>
          <PasswordInput id="login-password" name="password" value={password} onChange={setPassword} invalid={!!errors.password} autoComplete="current-password" describedBy={errors.password ? "login-password-error" : undefined} />
        </Field>
        <button type="submit" className="btn-primary w-full !min-h-[44px]" disabled={mutation.isPending} aria-busy={mutation.isPending}>
          {mutation.isPending ? <Spinner label="" /> : null}
          {mutation.isPending ? "Đang đăng nhập…" : "Đăng nhập"}
          {!mutation.isPending && <ArrowRight className="h-4 w-4" aria-hidden="true" />}
        </button>
      </form>
    </AuthLayout>
  );
}

// ---- Đăng ký -----------------------------------------------------------------------

export function RegisterPage() {
  useDocumentTitle("Đăng ký");
  const { signIn } = useAuth();
  const location = useLocation();
  const formRef = useRef<HTMLFormElement>(null);
  const [v, setV] = useState({ username: "", full_name: "", password: "", confirm: "" });
  const [errors, setErrors] = useState<Errors>({});
  const set = (k: keyof typeof v) => (val: string) => setV((s) => ({ ...s, [k]: val }));

  const mutation = useMutation({
    mutationFn: (body: { username: string; full_name: string; password: string }) => api.register(body),
    onSuccess: (t) => signIn(t),
    onError: (e) => {
      if (!isApiError(e)) return;
      const errs: Errors = {};
      if (e.code === "VALIDATION_ERROR" && e.details) {
        // field có dạng "username" hoặc "body.username" tuỳ phiên bản backend
        for (const d of e.details) {
          const key = d.field.split(".").pop() ?? "";
          if (key && !errs[key]) errs[key] = serverFieldMessage(key, d.message);
        }
      }
      if (e.code === "USERNAME_TAKEN") errs.username = e.message;
      if (Object.keys(errs).length) {
        setErrors(errs);
        focusFirstInvalid(formRef.current, errs);
      }
    },
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (mutation.isPending) return;
    const parsed = registerSchema.safeParse(v);
    if (!parsed.success) {
      const errs = zodErrors(parsed.error);
      setErrors(errs);
      focusFirstInvalid(formRef.current, errs);
      return;
    }
    setErrors({});
    mutation.mutate({ username: parsed.data.username, full_name: parsed.data.full_name, password: parsed.data.password });
  };

  const fieldMapped = mutation.isError && isApiError(mutation.error) && (mutation.error.code === "USERNAME_TAKEN" || (mutation.error.code === "VALIDATION_ERROR" && Object.keys(errors).length > 0));

  return (
    <AuthLayout
      title="Tạo tài khoản"
      subtitle="Tài khoản mới có vai trò người dùng; quản trị viên cấp quyền khi cần."
      footer={
        <>
          Đã có tài khoản?{" "}
          <Link to="/login" state={location.state} className="font-semibold text-sign-blue-deep underline-offset-2 hover:underline">
            Đăng nhập
          </Link>
        </>
      }
    >
      <form ref={formRef} onSubmit={submit} noValidate className="space-y-4" aria-label="Biểu mẫu đăng ký">
        {mutation.isError && !fieldMapped && (
          <Callout tone="error" title="Đăng ký không thành công">
            {isApiError(mutation.error) ? mutation.error.message : "Đã xảy ra lỗi không xác định"}
          </Callout>
        )}
        <Field label="Tên đăng nhập" htmlFor="reg-username" error={errors.username} hint="Ít nhất 3 ký tự: chữ không dấu, số, dấu _ . -">
          <input
            id="reg-username"
            name="username"
            className={clsx("input", errors.username && "input-invalid")}
            value={v.username}
            onChange={(e) => set("username")(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            autoFocus
            aria-invalid={!!errors.username}
            aria-describedby={errors.username ? "reg-username-error" : "reg-username-hint"}
          />
        </Field>
        <Field label="Họ và tên (không bắt buộc)" htmlFor="reg-fullname" error={errors.full_name}>
          <input id="reg-fullname" name="full_name" className={clsx("input", errors.full_name && "input-invalid")} value={v.full_name} onChange={(e) => set("full_name")(e.target.value)} autoComplete="name" aria-invalid={!!errors.full_name} />
        </Field>
        <Field label="Mật khẩu" htmlFor="reg-password" error={errors.password} hint="Ít nhất 8 ký tự, có cả chữ và số">
          <PasswordInput id="reg-password" name="password" value={v.password} onChange={set("password")} invalid={!!errors.password} autoComplete="new-password" describedBy={errors.password ? "reg-password-error" : "reg-password-hint"} />
        </Field>
        <Field label="Nhập lại mật khẩu" htmlFor="reg-confirm" error={errors.confirm}>
          <PasswordInput id="reg-confirm" name="confirm" value={v.confirm} onChange={set("confirm")} invalid={!!errors.confirm} autoComplete="new-password" describedBy={errors.confirm ? "reg-confirm-error" : undefined} />
        </Field>
        <button type="submit" className="btn-primary w-full !min-h-[44px]" disabled={mutation.isPending} aria-busy={mutation.isPending}>
          {mutation.isPending ? <Spinner label="" /> : null}
          {mutation.isPending ? "Đang tạo tài khoản…" : "Đăng ký"}
        </button>
      </form>
    </AuthLayout>
  );
}
