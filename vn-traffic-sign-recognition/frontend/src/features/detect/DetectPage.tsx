/** 01 · Nhận diện ảnh — POST /detect, hiển thị hộp + danh sách biển, phản hồi Đúng/Sai (PATCH /history/{run}/items/{item}). */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { History, ImageOff, ScanSearch } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ConfSlider, ImageDropzone, ModelSelect, ModelSpecs, clampConf } from "@/components/detection/controls";
import { RunMeta, RunViewer } from "@/components/detection/RunViewer";
import { Callout, Card, CardHeader, EmptyState, ErrorState, LoadingBlock, PageHeader, Spinner } from "@/components/ui";
import { errorMessage, isApiError } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { Run } from "@/lib/api/types";
import { pickUsableModels, useDocumentTitle, useModels, useObjectUrl } from "@/lib/hooks";

export default function DetectPage() {
  useDocumentTitle("Nhận diện ảnh");
  const qc = useQueryClient();
  const models = useModels();
  const { usable, def } = pickUsableModels(models.data?.items);

  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [modelId, setModelId] = useState<string>("");
  const [conf, setConf] = useState<number>(0.25);
  const [result, setResult] = useState<{ run: Run; file: File } | null>(null);
  const previewUrl = useObjectUrl(file);
  const resultUrl = useObjectUrl(result?.file ?? null);

  const model = usable.find((m) => m.id === modelId) ?? def;

  // Model mặc định (is_default) + ngưỡng vận hành của model khi danh sách sẵn sàng / model bị tắt giữa chừng.
  useEffect(() => {
    if (!def) return;
    if (!modelId || !usable.some((m) => m.id === modelId)) {
      setModelId(def.id);
      setConf(clampConf(def.operating_conf ?? 0.25));
    }
  }, [def, modelId, usable]);

  const mutation = useMutation({
    mutationFn: (v: { file: File; modelId: string; conf: number }) => api.detect(v.file, v.file.name, { modelId: v.modelId, conf: v.conf, kind: "image" }),
    onSuccess: (run, v) => {
      setResult({ run, file: v.file });
      void qc.invalidateQueries({ queryKey: qk.historyAll });
      void qc.invalidateQueries({ queryKey: qk.statsAll });
      void qc.invalidateQueries({ queryKey: ["health"] });
    },
    onError: (e) => {
      // Model vừa bị tắt / đổi ở nơi khác → nạp lại danh sách
      if (isApiError(e) && (e.code === "MODEL_DISABLED" || e.code === "NOT_FOUND")) void models.refetch();
    },
  });

  const onModelChange = (id: string) => {
    setModelId(id);
    const m = usable.find((x) => x.id === id);
    if (m) setConf(clampConf(m.operating_conf ?? 0.25));
  };

  const canRun = !!file && !!model && !mutation.isPending;
  const run = () => {
    if (!file || !model || mutation.isPending) return;
    mutation.mutate({ file, modelId: model.id, conf });
  };

  const stale = !!result && (result.file !== file || result.run.model_id !== model?.id || Math.abs(result.run.conf - conf) > 0.004);

  return (
    <>
      <PageHeader
        marker="01"
        title="Nhận diện ảnh"
        description="Tải một ảnh giao thông lên, chọn model và ngưỡng tin cậy. Hệ thống trả về vị trí, loại biển và độ tin cậy; mỗi lượt được lưu vào lịch sử của bạn."
        actions={
          <Link to="/history" className="btn-secondary">
            <History className="h-4 w-4" aria-hidden="true" />
            Lịch sử
          </Link>
        }
      />

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Card className="animate-fade-up">
          <CardHeader title="Ảnh đầu vào" subtitle="Ảnh được kiểm tra định dạng và dung lượng trước khi gửi; máy chủ kiểm tra lại." />
          <div className="card-pad space-y-3">
            <ImageDropzone
              file={file}
              previewUrl={previewUrl}
              disabled={mutation.isPending}
              onFile={(f) => {
                setFile(f);
                setFileError(null);
                mutation.reset();
              }}
              onError={setFileError}
            />
            {fileError && (
              <Callout tone="error" title="Không dùng được file này">
                {fileError}
              </Callout>
            )}
          </div>
        </Card>

        <Card className="animate-fade-up" style={{ animationDelay: "60ms" }}>
          <CardHeader title="Cấu hình nhận diện" />
          <div className="card-pad space-y-4">
            {models.isPending ? (
              <LoadingBlock className="!min-h-[140px]" label="Đang tải danh sách model…" />
            ) : models.isError ? (
              <ErrorState error={models.error} onRetry={() => void models.refetch()} title="Không tải được danh sách model" compact />
            ) : usable.length === 0 || !model ? (
              <EmptyState title="Chưa có model nào sẵn sàng" compact>
                Hệ thống chưa có model đang bật. Quản trị viên cần bật ít nhất một model ở trang Quản trị.
              </EmptyState>
            ) : (
              <>
                <ModelSelect id="detect-model" models={usable} value={model.id} onChange={onModelChange} disabled={mutation.isPending} />
                <div className="rounded-lg border border-paper-line bg-paper-soft p-3">
                  <ModelSpecs model={model} />
                </div>
                <ConfSlider id="detect-conf" value={conf} onChange={setConf} defaultValue={model.operating_conf} disabled={mutation.isPending} />
                <button type="button" className="btn-primary w-full !min-h-[46px] text-[15px]" disabled={!canRun} onClick={run} aria-busy={mutation.isPending} data-testid="detect-submit">
                  {mutation.isPending ? <Spinner label="" /> : <ScanSearch className="h-[18px] w-[18px]" aria-hidden="true" />}
                  {mutation.isPending ? "Đang nhận diện…" : "Nhận diện"}
                </button>
                {!file && <p className="text-center text-[12px] text-ink-3">Chọn một ảnh để bắt đầu.</p>}
              </>
            )}
          </div>
        </Card>
      </div>

      <section className="mt-4" aria-label="Kết quả nhận diện" aria-live="polite">
        {mutation.isPending ? (
          <Card>
            <div className="relative overflow-hidden">
              <LoadingBlock className="min-h-[240px]" label="Model đang xử lý ảnh… (lần chạy đầu cần nạp model nên có thể lâu hơn)" />
              <span className="pointer-events-none absolute inset-x-0 top-0 h-24 animate-scan bg-gradient-to-b from-transparent via-sign-blue/10 to-transparent" aria-hidden="true" />
            </div>
          </Card>
        ) : mutation.isError ? (
          <Card>
            <ErrorState error={mutation.error} title="Nhận diện không thành công" onRetry={canRun ? run : undefined} />
          </Card>
        ) : result && resultUrl ? (
          <Card className="animate-fade-up" data-testid="detect-result">
            <CardHeader
              title={
                <span className="flex flex-wrap items-center gap-x-2">
                  Kết quả <span className="num text-[13px] font-medium text-ink-3">· lượt #{result.run.id} · {result.run.image_name}</span>
                </span>
              }
              subtitle={<RunMeta run={result.run} className="mt-1.5" />}
            />
            <div className="card-pad space-y-3">
              {stale && (
                <Callout tone="info">
                  Bạn đã đổi ảnh, model hoặc ngưỡng sau lượt này. Bấm <strong>Nhận diện</strong> để chạy lại với cấu hình mới.
                </Callout>
              )}
              <RunViewer run={result.run} imageSrc={resultUrl} onRunChange={(next) => setResult((r) => (r ? { ...r, run: next } : r))} />
            </div>
          </Card>
        ) : (
          <Card>
            <EmptyState title="Chưa có kết quả" icon={<ImageOff className="h-5 w-5" />}>
              Kết quả sẽ hiện ở đây: ảnh kèm khung hộp theo màu nhóm biển và danh sách biển phát hiện để bạn xác nhận đúng/sai.
            </EmptyState>
          </Card>
        )}
        {mutation.isError && isApiError(mutation.error) && mutation.error.code === "VALIDATION_ERROR" && mutation.error.details?.length ? (
          <ul className="mt-2 list-inside list-disc text-[12.5px] text-sign-red-deep">
            {mutation.error.details.map((d, i) => (
              <li key={i}>
                <span className="num">{d.field}</span>: {d.message}
              </li>
            ))}
          </ul>
        ) : null}
        <span className="sr-only">{mutation.isError ? errorMessage(mutation.error) : ""}</span>
      </section>
    </>
  );
}
