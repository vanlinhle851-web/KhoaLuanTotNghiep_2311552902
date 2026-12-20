/** Điều khiển dùng chung cho Nhận diện / So sánh / Thời gian thực: chọn ảnh, chọn model, ngưỡng tin cậy. */
import clsx from "clsx";
import { ExternalLink, ImagePlus, RefreshCw, Star, Upload } from "lucide-react";
import { useId, useRef, useState, type DragEvent } from "react";
import type { ModelInfo } from "@/lib/api/types";
import { fmtFps, fmtMap, fmtMb, fmtMs, fmtNum } from "@/lib/format";
import { IMAGE_ACCEPT, MAX_IMAGE_MB, validateImageFile } from "@/lib/hooks";
import { Badge } from "@/components/ui";

// ---- chọn ảnh -------------------------------------------------------------------

export function ImageDropzone({
  file,
  previewUrl,
  onFile,
  onError,
  disabled,
  compact,
}: {
  file: File | null;
  previewUrl: string | null;
  onFile: (f: File) => void;
  onError: (message: string) => void;
  disabled?: boolean;
  compact?: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const id = useId();

  const accept = (f: File | undefined | null) => {
    if (!f) return;
    const err = validateImageFile(f);
    if (err) onError(err);
    else onFile(f);
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setOver(false);
    if (disabled) return;
    accept(e.dataTransfer.files?.[0]);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={onDrop}
      className={clsx(
        "relative overflow-hidden rounded-plate border-2 border-dashed transition-colors",
        over ? "border-sign-blue bg-sign-blue-soft" : "border-asphalt-300 calib-grid",
        disabled && "opacity-70",
      )}
    >
      <input
        ref={inputRef}
        id={id}
        data-testid="image-input"
        type="file"
        accept={IMAGE_ACCEPT}
        className="sr-only"
        disabled={disabled}
        onChange={(e) => {
          accept(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      {file && previewUrl ? (
        <div className={clsx("flex gap-3 p-3", compact ? "flex-col sm:flex-row sm:items-center" : "flex-col")}>
          <img src={previewUrl} alt={`Ảnh đã chọn: ${file.name}`} className={clsx("rounded-lg border border-paper-line bg-asphalt-950 object-contain", compact ? "h-20 w-full sm:w-32" : "max-h-[340px] min-h-[160px] w-full")} />
          <div className={clsx("min-w-0 flex-1", !compact && "flex flex-wrap items-center justify-between gap-x-4 gap-y-1")}>
            <div className="min-w-0">
            <p className="truncate text-[13.5px] font-semibold text-ink" title={file.name}>
              {file.name}
            </p>
            <p className="num mt-0.5 text-[12px] text-ink-3">
              {fmtNum(file.size / 1024 / 1024, 2)} MB · {file.type.replace("image/", "").toUpperCase() || "ảnh"}
            </p>
            </div>
            <label htmlFor={id} className={clsx("btn-secondary btn-sm cursor-pointer", compact && "mt-2", disabled && "pointer-events-none")}>
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Chọn ảnh khác
            </label>
          </div>
        </div>
      ) : (
        <label htmlFor={id} className={clsx("flex cursor-pointer flex-col items-center justify-center gap-2 px-5 text-center", compact ? "py-7" : "py-10", disabled && "cursor-not-allowed")}>
          <span className="flex h-12 w-12 items-center justify-center rounded-full bg-white text-sign-blue shadow-plate ring-1 ring-paper-line" aria-hidden="true">
            {over ? <Upload className="h-5 w-5" /> : <ImagePlus className="h-5 w-5" />}
          </span>
          <span className="text-[14.5px] font-semibold text-ink">Kéo-thả ảnh vào đây hoặc bấm để chọn</span>
          <span className="text-[12.5px] text-ink-3">
            JPEG, PNG, WebP hoặc BMP · tối đa {MAX_IMAGE_MB} MB
          </span>
        </label>
      )}
    </div>
  );
}

// ---- model ---------------------------------------------------------------------

export function modelLatency(m: ModelInfo): { ms: number | null; fps: number | null; device: string } | null {
  const lat = m.latency;
  if (!lat) return null;
  for (const [key, label] of [["gpu", "GPU"], ["gpu_fp16", "GPU FP16"], ["cpu", "CPU"]] as const) {
    const b = lat[key];
    if (b && (b.ms_p50 !== null || b.fps !== null)) return { ms: b.ms_p50, fps: b.fps, device: label };
  }
  return null;
}

export function ModelFlags({ model, recommendedId }: { model: Pick<ModelInfo, "is_default" | "recommended" | "comparable" | "enabled" | "id">; recommendedId?: string | null }) {
  return (
    <>
      {model.is_default && <Badge tone="blue">Mặc định</Badge>}
      {(model.recommended || recommendedId === model.id) && (
        <Badge tone="green" icon={<Star className="h-3 w-3" aria-hidden="true" />}>
          Khuyến nghị
        </Badge>
      )}
      {!model.comparable && (
        <Badge tone="violet" className="!whitespace-normal text-left" title="Model có sẵn của bên thứ ba — số đo chỉ để tham khảo">
          Tham chiếu – không so sánh công bằng
        </Badge>
      )}
      {!model.enabled && <Badge tone="neutral">Đang tắt</Badge>}
    </>
  );
}

/** Dòng thông số của một model: kiến trúc, mAP, độ trễ (nếu có), nguồn gốc. */
export function ModelSpecs({ model, className }: { model: ModelInfo; className?: string }) {
  const lat = modelLatency(model);
  const m = model.metrics;
  return (
    <div className={clsx("space-y-2", className)}>
      <div className="flex flex-wrap items-center gap-1.5">
        <ModelFlags model={model} />
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[12.5px] xs:grid-cols-3">
        <div>
          <dt className="text-ink-3">Kiến trúc</dt>
          <dd className="font-semibold text-ink">{model.arch}</dd>
        </div>
        <div>
          <dt className="text-ink-3">Ảnh vào</dt>
          <dd className="num font-semibold text-ink">{model.imgsz} px</dd>
        </div>
        <div>
          <dt className="text-ink-3">Kích thước</dt>
          <dd className="num font-semibold text-ink">{fmtMb(model.size_mb)}</dd>
        </div>
        <div>
          <dt className="text-ink-3">mAP@0.5{m ? ` (${m.split})` : ""}</dt>
          <dd className="num font-semibold text-ink">{fmtMap(m?.map50)}</dd>
        </div>
        <div>
          <dt className="text-ink-3">mAP@0.5:0.95</dt>
          <dd className="num font-semibold text-ink">{fmtMap(m?.map50_95)}</dd>
        </div>
        <div>
          <dt className="text-ink-3">Độ trễ{lat ? ` (${lat.device})` : ""}</dt>
          <dd className="num font-semibold text-ink">{lat ? `${fmtMs(lat.ms)}${lat.fps !== null ? ` · ${fmtFps(lat.fps)} FPS` : ""}` : "Chưa đo"}</dd>
        </div>
      </dl>
      <p className="text-[12px] text-ink-3">{model.family_label}</p>
      {!model.comparable && model.provenance && (
        <p className="text-[12px] leading-relaxed text-ink-3">
          Nguồn: <span className="font-medium text-ink-2">{model.provenance.author ?? "bên thứ ba"}</span>
          {model.provenance.url && (
            <>
              {" · "}
              <a href={model.provenance.url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-0.5 font-medium text-sign-blue-deep underline-offset-2 hover:underline">
                trang gốc
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            </>
          )}
        </p>
      )}
    </div>
  );
}

/** Nhãn ngắn trong ô chọn; mAP, độ trễ… nằm ở khối thông số ngay bên dưới nên không lặp lại ở đây. */
export function modelOptionLabel(m: ModelInfo, all: ModelInfo[] = []): string {
  // hai thí nghiệm cùng kiến trúc có thể trùng tên hiển thị -> thêm mã thí nghiệm để phân biệt
  const clash = all.some((o) => o.id !== m.id && o.name === m.name);
  const name = clash ? `${m.name} (${m.id})` : m.name;
  return m.is_default ? `${name} · mặc định` : name;
}

export function ModelSelect({ models, value, onChange, disabled, id, label = "Model" }: { models: ModelInfo[]; value: string; onChange: (id: string) => void; disabled?: boolean; id: string; label?: string }) {
  return (
    <div>
      <label htmlFor={id} className="label">
        {label}
      </label>
      <select id={id} className="input truncate !pr-9" value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
        {models.map((m) => (
          <option key={m.id} value={m.id}>
            {modelOptionLabel(m, models)}
          </option>
        ))}
      </select>
    </div>
  );
}

// ---- ngưỡng tin cậy ---------------------------------------------------------------

export const CONF_MIN = 0.05;
export const CONF_MAX = 0.95;

export function clampConf(v: number): number {
  return Math.min(CONF_MAX, Math.max(CONF_MIN, Math.round(v * 100) / 100));
}

export function ConfSlider({ value, onChange, defaultValue, disabled, id, label = "Ngưỡng tin cậy" }: { value: number; onChange: (v: number) => void; defaultValue?: number | null; disabled?: boolean; id: string; label?: string }) {
  const hasDefault = defaultValue !== null && defaultValue !== undefined;
  const atDefault = hasDefault && Math.abs(value - defaultValue) < 0.005;
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between gap-2">
        <label htmlFor={id} className="text-[13px] font-medium text-ink-2">
          {label}
        </label>
        <output htmlFor={id} className="num text-[15px] font-semibold text-ink">
          {fmtNum(value, 2)}
        </output>
      </div>
      <input
        id={id}
        type="range"
        min={CONF_MIN}
        max={CONF_MAX}
        step={0.01}
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(clampConf(Number(e.target.value)))}
        className="block h-6 w-full cursor-pointer disabled:cursor-not-allowed"
        aria-valuetext={`Ngưỡng ${fmtNum(value, 2)}`}
      />
      <div className="mt-0.5 flex items-center justify-between text-[11.5px] text-ink-3">
        <span className="num">0,05 · nhiều biển hơn</span>
        <span className="num">ít báo nhầm hơn · 0,95</span>
      </div>
      {hasDefault && (
        <p className="mt-1.5 text-[12px] text-ink-3">
          Ngưỡng vận hành của model: <span className="num font-semibold text-ink-2">{fmtNum(defaultValue, 2)}</span>
          {!atDefault && (
            <>
              {" · "}
              <button type="button" className="font-semibold text-sign-blue-deep underline-offset-2 hover:underline" disabled={disabled} onClick={() => onChange(clampConf(defaultValue))}>
                Đặt lại
              </button>
            </>
          )}
        </p>
      )}
    </div>
  );
}
