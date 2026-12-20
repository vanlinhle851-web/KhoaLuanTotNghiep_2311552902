/**
 * 03 · Thời gian thực — webcam hoặc file video cục bộ → khung JPEG qua WebSocket /api/v1/realtime.
 * Chỉ gửi khung kế tiếp sau khi nhận kết quả khung trước (không dồn hàng đợi). Khung không được lưu
 * vào lịch sử; người dùng lưu khung cần giữ bằng "Lưu khung hình" (POST /detect, kind=snapshot).
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Camera, CameraOff, FileVideo, Plug, RotateCw, Save, Square, Unplug, Video } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { BoxLayer, type OverlayBox } from "@/components/detection/BoxLayer";
import { ConfSlider, ModelSelect, ModelSpecs, clampConf } from "@/components/detection/controls";
import { SignPlate, SignThumb } from "@/components/signs";
import { useToast } from "@/components/Toast";
import { Badge, Callout, Card, CardHeader, EmptyState, ErrorState, LoadingBlock, PageHeader, Spinner } from "@/components/ui";
import { errorMessage, realtimeUrl } from "@/lib/api/client";
import { api, qk } from "@/lib/api/endpoints";
import type { LiveDetection, RealtimeMessage } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { fmtFps, fmtInt, fmtMs, fmtPct } from "@/lib/format";
import { pickUsableModels, useDebounced, useDocumentTitle, useModels } from "@/lib/hooks";

type Source = "camera" | "file";
type Phase = "idle" | "starting" | "running";
type Link_ = "closed" | "connecting" | "open" | "lost";

const SEND_MAX_SIDE = 960; // cạnh dài tối đa của khung gửi đi (giảm băng thông, giữ được biển nhỏ)
const SNAPSHOT_MAX_SIDE = 4096; // giới hạn cạnh ảnh của server (max_image_side)
const FPS_WINDOW_MS = 3000;

interface Frame {
  dets: LiveDetection[];
  w: number;
  h: number;
}

interface SeenEntry {
  det: LiveDetection;
  frames: number;
  best: number;
  lastAt: number;
}

function cameraErrorMessage(e: unknown): string {
  const name = e instanceof DOMException ? e.name : "";
  if (name === "NotAllowedError" || name === "SecurityError") return "Trình duyệt đã từ chối quyền dùng camera. Hãy cho phép camera cho trang này (biểu tượng ổ khoá trên thanh địa chỉ) rồi thử lại, hoặc dùng file video.";
  if (name === "NotFoundError" || name === "OverconstrainedError") return "Không tìm thấy camera nào trên thiết bị. Bạn có thể dùng file video cục bộ thay thế.";
  if (name === "NotReadableError" || name === "AbortError") return "Camera đang được ứng dụng khác sử dụng hoặc không đọc được. Đóng ứng dụng đó rồi thử lại.";
  return `Không mở được camera: ${e instanceof Error ? e.message : "lỗi không xác định"}`;
}

function drawFrame(video: HTMLVideoElement, canvas: HTMLCanvasElement, maxSide: number): boolean {
  const vw = video.videoWidth;
  const vh = video.videoHeight;
  if (!vw || !vh) return false;
  const s = Math.min(1, maxSide / Math.max(vw, vh));
  const w = Math.max(32, Math.round(vw * s));
  const h = Math.max(32, Math.round(vh * s));
  if (canvas.width !== w) canvas.width = w;
  if (canvas.height !== h) canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) return false;
  ctx.drawImage(video, 0, 0, w, h);
  return true;
}

function toJpeg(canvas: HTMLCanvasElement, quality: number): Promise<Blob | null> {
  return new Promise((resolve) => canvas.toBlob((b) => resolve(b), "image/jpeg", quality));
}

export default function RealtimePage() {
  useDocumentTitle("Thời gian thực");
  const toast = useToast();
  const qc = useQueryClient();
  const { signOut } = useAuth();
  const models = useModels();
  const { usable, def } = pickUsableModels(models.data?.items);

  const [modelId, setModelId] = useState("");
  const [conf, setConf] = useState(0.25);
  const model = usable.find((m) => m.id === modelId) ?? def;

  const [source, setSource] = useState<Source | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [link, setLink] = useState<Link_>("closed");
  const [sourceError, setSourceError] = useState<string | null>(null);
  const [linkError, setLinkError] = useState<string | null>(null);
  const [frameError, setFrameError] = useState<string | null>(null);
  const [frame, setFrame] = useState<Frame | null>(null);
  const [stats, setStats] = useState<{ fps: number | null; latency: number | null; roundTrip: number | null; frames: number }>({ fps: null, latency: null, roundTrip: null, frames: 0 });
  const [seen, setSeen] = useState<SeenEntry[]>([]);
  const [ratio, setRatio] = useState(16 / 9);
  const [fileName, setFileName] = useState<string | null>(null);
  const [slow, setSlow] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const objectUrlRef = useRef<string | null>(null);
  const cfgRef = useRef<{ modelId: string; conf: number }>({ modelId: "", conf: 0.25 });
  const serverCfgRef = useRef<{ modelId: string; conf: number } | null>(null);
  const loopRef = useRef({ active: false, ready: false, awaiting: false, sentAt: 0, lastVideoTime: -1, timer: 0, stamps: [] as number[], frames: 0, source: null as Source | null });
  const seenRef = useRef(new Map<number, SeenEntry>());
  const mountedRef = useRef(true);

  // model mặc định + ngưỡng vận hành
  useEffect(() => {
    if (!def) return;
    if (!modelId || !usable.some((m) => m.id === modelId)) {
      setModelId(def.id);
      setConf(clampConf(def.operating_conf ?? 0.25));
    }
  }, [def, modelId, usable]);

  cfgRef.current = { modelId: model?.id ?? "", conf };

  // ---- vòng gửi khung -----------------------------------------------------------
  const schedule = useCallback((delay: number) => {
    const L = loopRef.current;
    window.clearTimeout(L.timer);
    if (!L.active) return;
    L.timer = window.setTimeout(() => void sendFrame(), delay);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sendFrame = useCallback(async () => {
    const L = loopRef.current;
    const ws = wsRef.current;
    const video = videoRef.current;
    if (!L.active || !ws || ws.readyState !== WebSocket.OPEN || !L.ready || L.awaiting || !video) return;
    if (video.readyState < 2 || !video.videoWidth) return schedule(120);
    // file video đang tạm dừng/kết thúc và khung chưa đổi → không gửi lại cùng một khung
    if (L.source === "file" && (video.paused || video.ended) && video.currentTime === L.lastVideoTime) return schedule(200);
    canvasRef.current ??= document.createElement("canvas");
    if (!drawFrame(video, canvasRef.current, SEND_MAX_SIDE)) return schedule(120);
    const t = video.currentTime;
    const blob = await toJpeg(canvasRef.current, 0.8);
    if (!L.active || wsRef.current !== ws || ws.readyState !== WebSocket.OPEN || L.awaiting) return;
    if (!blob) return schedule(120);
    L.awaiting = true;
    L.sentAt = performance.now();
    L.lastVideoTime = t;
    ws.send(blob);
  }, [schedule]);

  const closeSocket = useCallback(() => {
    const ws = wsRef.current;
    wsRef.current = null;
    const L = loopRef.current;
    L.ready = false;
    L.awaiting = false;
    window.clearTimeout(L.timer);
    if (ws) {
      ws.onopen = ws.onmessage = ws.onclose = ws.onerror = null;
      if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) ws.close(1000);
    }
  }, []);

  const connect = useCallback(() => {
    closeSocket();
    const cfg = cfgRef.current;
    setLink("connecting");
    setLinkError(null);
    setFrameError(null);
    let ws: WebSocket;
    try {
      ws = new WebSocket(realtimeUrl(cfg.modelId || null, cfg.conf));
    } catch {
      setLink("lost");
      setLinkError("Không tạo được kết nối WebSocket tới máy chủ.");
      return;
    }
    ws.binaryType = "arraybuffer";
    wsRef.current = ws;
    const L = loopRef.current;
    let fatal: string | null = null;
    let lastError: { code: string; message: string } | null = null;

    ws.onmessage = (ev) => {
      if (wsRef.current !== ws || typeof ev.data !== "string") return;
      let msg: RealtimeMessage;
      try {
        msg = JSON.parse(ev.data) as RealtimeMessage;
      } catch {
        return;
      }
      if (msg.type === "ready") {
        serverCfgRef.current = { modelId: msg.model_id, conf: msg.conf };
        L.ready = true;
        setLink("open");
        setLinkError(null);
        if (!L.awaiting) schedule(0);
      } else if (msg.type === "result") {
        const now = performance.now();
        L.awaiting = false;
        L.frames += 1;
        L.stamps.push(now);
        while (L.stamps.length > 2 && now - L.stamps[0]! > FPS_WINDOW_MS) L.stamps.shift();
        const span = now - (L.stamps[0] ?? now);
        const fps = L.stamps.length > 1 && span > 0 ? ((L.stamps.length - 1) * 1000) / span : null;
        setStats({ fps, latency: msg.latency_ms, roundTrip: now - L.sentAt, frames: L.frames });
        setFrame({ dets: msg.detections, w: msg.image_w, h: msg.image_h });
        setFrameError(null);
        setSlow(false);
        if (msg.detections.length) {
          const m = seenRef.current;
          const counted = new Set<number>();
          for (const d of msg.detections) {
            const e = m.get(d.class_id);
            if (!e) m.set(d.class_id, { det: d, frames: 1, best: d.score, lastAt: now });
            else {
              if (!counted.has(d.class_id)) e.frames += 1;
              if (d.score > e.best) {
                e.best = d.score;
                e.det = d;
              }
              e.lastAt = now;
            }
            counted.add(d.class_id);
          }
          setSeen([...m.values()].sort((a, b) => b.lastAt - a.lastAt));
        }
        schedule(0);
      } else if (msg.type === "error") {
        lastError = { code: msg.code, message: msg.message };
        if (!L.ready) fatal = msg.message; // lỗi khi mở kết nối (token / model / ngưỡng) — server sẽ đóng
        setFrameError(msg.message);
        if (msg.code === "UNAUTHENTICATED") fatal = msg.message;
        if (L.awaiting) {
          L.awaiting = false;
          schedule(600);
        }
      }
    };
    ws.onclose = (ev) => {
      if (wsRef.current !== ws) return;
      wsRef.current = null;
      L.ready = false;
      L.awaiting = false;
      window.clearTimeout(L.timer);
      if (ev.code === 4401) {
        // token hết hạn hoặc tài khoản bị khoá giữa phiên: dừng hẳn, không kết nối lại
        signOut(lastError?.code === "UNAUTHENTICATED" || lastError?.code === "ACCOUNT_LOCKED" ? `${lastError.message}. Vui lòng đăng nhập lại.` : "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
        return;
      }
      if (ev.code === 4400 && lastError) {
        // server chủ động đóng (model bị tắt / bị gỡ, tham số sai): hiện đúng lý do và nạp lại danh sách model
        fatal = lastError.code === "MODEL_DISABLED" || lastError.code === "NOT_FOUND" ? `${lastError.message}. Chọn model khác rồi bấm Kết nối lại.` : lastError.message;
        void qc.invalidateQueries({ queryKey: qk.models });
      }
      setFrameError(null);
      setLink("lost");
      setLinkError(fatal ?? "Mất kết nối tới máy chủ nhận diện. Kiểm tra backend rồi bấm Kết nối lại.");
    };
    ws.onerror = () => {
      /* onclose sẽ được gọi ngay sau đó và xử lý trạng thái */
    };
  }, [closeSocket, schedule, signOut, qc]);

  // ---- nguồn hình -----------------------------------------------------------------
  const releaseSource = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    const v = videoRef.current;
    if (v) {
      v.pause();
      v.srcObject = null;
      v.removeAttribute("src");
      v.load();
    }
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
  }, []);

  const stop = useCallback(() => {
    const L = loopRef.current;
    L.active = false;
    L.source = null;
    closeSocket();
    releaseSource();
    if (!mountedRef.current) return;
    setPhase("idle");
    setLink("closed");
    setSource(null);
    setFrame(null);
    setLinkError(null);
    setFrameError(null);
    setSlow(false);
    setFileName(null);
  }, [closeSocket, releaseSource]);

  const begin = useCallback(
    (src: Source) => {
      const L = loopRef.current;
      L.active = true;
      L.source = src;
      L.frames = 0;
      L.stamps = [];
      L.lastVideoTime = -1;
      seenRef.current = new Map();
      setSeen([]);
      setStats({ fps: null, latency: null, roundTrip: null, frames: 0 });
      setFrame(null);
      setSource(src);
      setPhase("running");
      connect();
    },
    [connect],
  );

  const startCamera = useCallback(async () => {
    stop();
    setSourceError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setSourceError("Trình duyệt không cho phép dùng camera ở địa chỉ này (cần HTTPS hoặc localhost). Bạn có thể dùng file video cục bộ.");
      return;
    }
    setPhase("starting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
      if (!mountedRef.current) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      streamRef.current = stream;
      const v = videoRef.current!;
      v.srcObject = stream;
      v.muted = true;
      await v.play();
      // camera bị rút / thu hồi quyền giữa chừng
      stream.getVideoTracks()[0]?.addEventListener("ended", () => {
        if (streamRef.current === stream) {
          stop();
          setSourceError("Camera đã ngắt (thiết bị bị rút hoặc quyền bị thu hồi).");
        }
      });
      begin("camera");
    } catch (e) {
      releaseSource();
      if (!mountedRef.current) return;
      setPhase("idle");
      setSourceError(cameraErrorMessage(e));
    }
  }, [begin, releaseSource, stop]);

  const startFile = useCallback(
    async (file: File) => {
      stop();
      setSourceError(null);
      const v = videoRef.current!;
      if (!file.type.startsWith("video/") || v.canPlayType(file.type) === "") {
        setSourceError(`Trình duyệt không phát được định dạng video này (${file.type || "không rõ"}). Hãy dùng MP4 (H.264) hoặc WebM.`);
        return;
      }
      setPhase("starting");
      const url = URL.createObjectURL(file);
      objectUrlRef.current = url;
      v.srcObject = null;
      v.src = url;
      v.muted = true;
      v.loop = true;
      try {
        await v.play();
      } catch (e) {
        releaseSource();
        if (!mountedRef.current) return;
        setPhase("idle");
        setSourceError(`Không phát được file video: ${e instanceof Error ? e.message : "định dạng không được hỗ trợ"}`);
        return;
      }
      if (!mountedRef.current) return;
      setFileName(file.name);
      begin("file");
    },
    [begin, releaseSource, stop],
  );

  // dừng sạch khi rời trang
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      loopRef.current.active = false;
      closeSocket();
      releaseSource();
    };
  }, [closeSocket, releaseSource]);

  // đổi model / ngưỡng ngay khi đang chạy: gửi JSON cấu hình qua WebSocket
  const debouncedConf = useDebounced(conf, 160);
  useEffect(() => {
    const ws = wsRef.current;
    const id = model?.id;
    if (!ws || ws.readyState !== WebSocket.OPEN || !loopRef.current.ready || !id) return;
    const s = serverCfgRef.current;
    if (s && s.modelId === id && Math.abs(s.conf - debouncedConf) < 0.005) return;
    ws.send(JSON.stringify({ model_id: id, conf: debouncedConf }));
  }, [model?.id, debouncedConf, link]);

  // cảnh báo máy chủ phản hồi chậm + làm mới FPS khi không có khung mới
  useEffect(() => {
    if (phase !== "running") return;
    const t = window.setInterval(() => {
      const L = loopRef.current;
      const now = performance.now();
      setSlow(L.awaiting && now - L.sentAt > 4000);
      if (L.stamps.length && now - L.stamps[L.stamps.length - 1]! > FPS_WINDOW_MS) {
        L.stamps = [];
        setStats((s) => (s.fps === null ? s : { ...s, fps: null }));
      }
    }, 1000);
    return () => window.clearInterval(t);
  }, [phase]);

  // ---- lưu khung hình ---------------------------------------------------------------
  const snapshot = useMutation({
    mutationFn: async () => {
      const v = videoRef.current;
      const canvas = document.createElement("canvas");
      if (!v || !drawFrame(v, canvas, SNAPSHOT_MAX_SIDE)) throw new Error("Chưa có khung hình để lưu.");
      const blob = await toJpeg(canvas, 0.92);
      if (!blob) throw new Error("Không tạo được ảnh từ khung hình hiện tại.");
      const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
      return api.detect(blob, `khung-hinh-${stamp}.jpg`, { modelId: cfgRef.current.modelId || null, conf: cfgRef.current.conf, kind: "snapshot" });
    },
    onSuccess: (run) => {
      void qc.invalidateQueries({ queryKey: qk.historyAll });
      void qc.invalidateQueries({ queryKey: qk.statsAll });
      toast.success(
        `Đã lưu khung hình vào lịch sử (lượt #${run.id}, ${run.n_detections} biển).`,
        <Link to="/history?kind=snapshot" className="font-semibold text-[#84CAFF] underline-offset-2 hover:underline">
          Mở lịch sử
        </Link>,
      );
    },
    onError: (e) => toast.error(`Không lưu được khung hình: ${errorMessage(e)}`),
  });

  const boxes: OverlayBox[] = useMemo(
    () => (frame?.dets ?? []).map((d, i) => ({ key: i, box: d.box, group: d.group, code: d.class_code, name: d.name_vi, score: d.score, trusted: d.trusted })),
    [frame],
  );

  const current = useMemo(() => {
    const m = new Map<number, { det: LiveDetection; count: number }>();
    for (const d of frame?.dets ?? []) {
      const e = m.get(d.class_id);
      if (!e) m.set(d.class_id, { det: d, count: 1 });
      else {
        e.count += 1;
        if (d.score > e.det.score) e.det = d;
      }
    }
    return [...m.values()].sort((a, b) => b.det.score - a.det.score);
  }, [frame]);

  const running = phase === "running";
  const linkPill =
    link === "open" ? { tone: "green" as const, text: "Đã kết nối", icon: <Plug className="h-3 w-3" aria-hidden="true" /> }
    : link === "connecting" ? { tone: "blue" as const, text: "Đang kết nối…", icon: <Spinner className="h-3 w-3" label="" /> }
    : link === "lost" ? { tone: "red" as const, text: "Mất kết nối", icon: <Unplug className="h-3 w-3" aria-hidden="true" /> }
    : { tone: "neutral" as const, text: "Chưa kết nối", icon: <Unplug className="h-3 w-3" aria-hidden="true" /> };

  return (
    <>
      <PageHeader marker="03" title="Nhận diện thời gian thực" description="Dùng webcam hoặc một file video trên máy. Từng khung hình được gửi tới model qua WebSocket và khung hộp vẽ phủ lên video; khung hình không tự lưu vào lịch sử." />

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-4">
          <Card className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-paper-line px-4 py-2.5">
              <div className="flex min-w-0 items-center gap-2">
                <Badge tone={linkPill.tone} icon={linkPill.icon}>
                  {linkPill.text}
                </Badge>
                {source && (
                  <span className="min-w-0 truncate text-[12.5px] text-ink-3">
                    Nguồn: {source === "camera" ? "webcam" : `file video${fileName ? ` · ${fileName}` : ""}`}
                  </span>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button type="button" className="btn-secondary btn-sm" onClick={() => void startCamera()} disabled={phase === "starting" || !model}>
                  <Camera className="h-4 w-4" aria-hidden="true" />
                  {source === "camera" ? "Bật lại camera" : "Bật camera"}
                </button>
                <button type="button" className="btn-secondary btn-sm" onClick={() => fileInputRef.current?.click()} disabled={phase === "starting" || !model}>
                  <FileVideo className="h-4 w-4" aria-hidden="true" />
                  Chọn file video
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="video/*"
                  className="sr-only"
                  aria-label="Chọn file video cục bộ"
                  data-testid="video-input"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) void startFile(f);
                  }}
                />
                {running && (
                  <button type="button" className="btn-danger btn-sm" onClick={stop}>
                    <Square className="h-3.5 w-3.5" aria-hidden="true" />
                    Dừng
                  </button>
                )}
              </div>
            </div>

            <div className="flex justify-center bg-asphalt-950">
              <div className="relative w-full" style={{ aspectRatio: String(ratio), maxWidth: `calc(70vh * ${ratio})` }} data-testid="realtime-stage">
                <video
                  ref={videoRef}
                  playsInline
                  muted
                  controls={source === "file"}
                  className={clsx("absolute inset-0 h-full w-full bg-asphalt-950 object-fill", !running && "invisible")}
                  aria-label={source === "file" ? "Video đang nhận diện" : "Hình từ webcam đang nhận diện"}
                  onLoadedMetadata={(e) => {
                    const v = e.currentTarget;
                    if (v.videoWidth && v.videoHeight) setRatio(v.videoWidth / v.videoHeight);
                  }}
                  onSeeked={() => schedule(0)}
                />
                {running && frame && <BoxLayer imageW={frame.w} imageH={frame.h} boxes={boxes} interactive={false} />}

                {!running && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 px-6 text-center text-asphalt-300">
                    {phase === "starting" ? (
                      <>
                        <Spinner className="h-7 w-7 text-lane" label="" />
                        <p className="text-sm">Đang mở nguồn hình…</p>
                      </>
                    ) : (
                      <>
                        <span className="flex h-14 w-14 items-center justify-center rounded-full border border-asphalt-600 bg-asphalt-800 text-lane" aria-hidden="true">
                          <Video className="h-6 w-6" />
                        </span>
                        <div>
                          <p className="text-[16px] font-semibold text-white">Chưa có nguồn hình</p>
                          <p className="mt-1 max-w-md text-[13px] leading-relaxed">Bật webcam hoặc chọn một file video (MP4, WebM) trên máy để bắt đầu nhận diện từng khung hình.</p>
                        </div>
                        <div className="flex flex-wrap justify-center gap-2">
                          <button type="button" className="btn border-lane bg-lane text-asphalt-950 hover:bg-[#FEC84B]" onClick={() => void startCamera()} disabled={!model}>
                            <Camera className="h-4 w-4" aria-hidden="true" />
                            Bật camera
                          </button>
                          <button type="button" className="btn border-asphalt-500 bg-asphalt-800 text-white hover:bg-asphalt-700" onClick={() => fileInputRef.current?.click()} disabled={!model}>
                            <FileVideo className="h-4 w-4" aria-hidden="true" />
                            Chọn file video
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                )}

                {running && link === "lost" && (
                  <div className="absolute inset-0 z-40 flex flex-col items-center justify-center gap-3 bg-asphalt-950/80 px-6 text-center" role="alert">
                    <Unplug className="h-7 w-7 text-[#F97066]" aria-hidden="true" />
                    <p className="max-w-md text-[14px] font-semibold text-white">{linkError ?? "Mất kết nối tới máy chủ."}</p>
                    <button type="button" className="btn border-lane bg-lane text-asphalt-950 hover:bg-[#FEC84B]" onClick={connect}>
                      <RotateCw className="h-4 w-4" aria-hidden="true" />
                      Kết nối lại
                    </button>
                  </div>
                )}
                {running && link === "connecting" && (
                  <div className="absolute left-3 top-3 z-40 flex items-center gap-2 rounded-md bg-asphalt-950/80 px-2.5 py-1.5 text-[12px] font-medium text-white" role="status">
                    <Spinner className="h-3.5 w-3.5" label="" /> Đang kết nối máy chủ nhận diện…
                  </div>
                )}
                {running && link === "open" && slow && (
                  <div className="absolute left-3 top-3 z-40 flex items-center gap-2 rounded-md bg-asphalt-950/80 px-2.5 py-1.5 text-[12px] font-medium text-white" role="status">
                    <Spinner className="h-3.5 w-3.5" label="" /> Máy chủ đang xử lý chậm (có thể đang nạp model)…
                  </div>
                )}
              </div>
            </div>

            <dl className="grid grid-cols-2 divide-x divide-y divide-paper-line border-t border-paper-line sm:grid-cols-4 sm:divide-y-0" aria-live="off">
              {[
                { k: "FPS thực tế", v: fmtFps(stats.fps), testid: "rt-fps" },
                { k: "Độ trễ suy luận (máy chủ)", v: fmtMs(stats.latency) },
                { k: "Độ trễ khứ hồi", v: fmtMs(stats.roundTrip) },
                { k: "Khung đã xử lý", v: fmtInt(stats.frames), testid: "rt-frames" },
              ].map((s) => (
                <div key={s.k} className="px-4 py-3">
                  <dt className="eyebrow">{s.k}</dt>
                  <dd className="mt-1 text-[22px] font-semibold leading-7 text-ink" data-testid={s.testid}>
                    {s.v}
                  </dd>
                </div>
              ))}
            </dl>
          </Card>

          {sourceError && (
            <Callout tone="error" title="Không mở được nguồn hình" action={<button type="button" className="btn-secondary btn-sm" onClick={() => setSourceError(null)}>Đã hiểu</button>}>
              <span className="flex items-start gap-2">
                <CameraOff className="mt-0.5 h-4 w-4 shrink-0 text-sign-red" aria-hidden="true" />
                {sourceError}
              </span>
            </Callout>
          )}
          {running && link === "open" && frameError && <Callout tone="warn" title="Máy chủ báo lỗi cho khung hình gần nhất">{frameError}</Callout>}
        </div>

        <div className="min-w-0 space-y-4">
          <Card>
            <CardHeader title="Cấu hình" subtitle="Đổi model hoặc ngưỡng có hiệu lực ngay khi đang chạy." />
            <div className="card-pad space-y-4">
              {models.isPending ? (
                <LoadingBlock className="!min-h-[120px]" label="Đang tải danh sách model…" />
              ) : models.isError ? (
                <ErrorState error={models.error} onRetry={() => void models.refetch()} title="Không tải được danh sách model" compact />
              ) : !model ? (
                <EmptyState title="Chưa có model nào sẵn sàng" compact>
                  Quản trị viên cần bật ít nhất một model ở trang Quản trị.
                </EmptyState>
              ) : (
                <>
                  <ModelSelect
                    id="rt-model"
                    models={usable}
                    value={model.id}
                    onChange={(id) => {
                      setModelId(id);
                      const m = usable.find((x) => x.id === id);
                      if (m) setConf(clampConf(m.operating_conf ?? 0.25));
                    }}
                  />
                  <div className="rounded-lg border border-paper-line bg-paper-soft p-3">
                    <ModelSpecs model={model} />
                  </div>
                  <ConfSlider id="rt-conf" value={conf} onChange={setConf} defaultValue={model.operating_conf} />
                  <button type="button" className="btn-primary w-full" disabled={!running || !frame || snapshot.isPending} onClick={() => snapshot.mutate()} aria-busy={snapshot.isPending}>
                    {snapshot.isPending ? <Spinner label="" /> : <Save className="h-4 w-4" aria-hidden="true" />}
                    {snapshot.isPending ? "Đang lưu…" : "Lưu khung hình"}
                  </button>
                  <p className="text-[12px] leading-relaxed text-ink-3">Khung hiện tại được nhận diện lại ở độ phân giải gốc và lưu vào lịch sử với loại “Khung hình”.</p>
                </>
              )}
            </div>
          </Card>

          <Card>
            <CardHeader title="Biển đang thấy" subtitle={running ? `${fmtInt(frame?.dets.length ?? 0)} biển trong khung hiện tại` : "Chưa chạy"} />
            {current.length === 0 ? (
              <EmptyState title={running ? "Khung hiện tại không có biển báo" : "Chưa có dữ liệu"} compact>
                {running ? "Hướng camera về phía biển báo hoặc tua video tới đoạn có biển." : "Bật camera hoặc chọn file video để bắt đầu."}
              </EmptyState>
            ) : (
              <ul className="divide-y divide-paper-line/80" aria-label="Biển trong khung hiện tại">
                {current.map(({ det: d, count }) => (
                  <li key={d.class_id} className="flex items-center gap-3 px-4 py-2.5">
                    <SignThumb classId={d.class_id} code={d.class_code} name={d.name_vi} group={d.group} size={40} />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <SignPlate code={d.class_code} group={d.group} size="sm" />
                        {count > 1 && <Badge tone="neutral">×{count}</Badge>}
                        {!d.trusted && <Badge tone="amber">Cần kiểm tra</Badge>}
                      </div>
                      <p className="mt-0.5 truncate text-[13px] font-medium text-ink">{d.name_vi}</p>
                    </div>
                    <span className="num text-[13px] font-semibold text-ink">{fmtPct(d.score)}</span>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          {seen.length > 0 && (
            <Card>
              <CardHeader title="Đã gặp trong phiên" subtitle={`${fmtInt(seen.length)} loại biển · mới nhất ở trên`} />
              <ul className="scroll-thin max-h-[260px] divide-y divide-paper-line/80 overflow-y-auto" aria-label="Các loại biển đã gặp trong phiên này">
                {seen.map((s) => (
                  <li key={s.det.class_id} className="flex items-center gap-3 px-4 py-2">
                    <SignPlate code={s.det.class_code} group={s.det.group} size="sm" />
                    <span className="min-w-0 flex-1 truncate text-[12.5px] text-ink-2">{s.det.name_vi}</span>
                    <span className="num whitespace-nowrap text-[11.5px] text-ink-3">
                      {fmtInt(s.frames)} khung · cao nhất {fmtPct(s.best)}
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
