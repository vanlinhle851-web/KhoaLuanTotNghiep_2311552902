/**
 * Kiểu dữ liệu của API VN-TSR — viết tay theo docs/api/openapi.json và mã nguồn backend
 * (routers/*.py, services/detection_service.py: run_to_dict / detection_payload, ml/make_report.py).
 * Phần lớn endpoint trả dict tự do nên OpenAPI không mô tả response; nguồn sự thật là mã backend.
 */

export type Role = "admin" | "user";

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  /** ISO-8601 theo giờ UTC, KHÔNG kèm múi giờ (xem lib/format.parseServerDate). */
  created_at: string;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

// ---- Danh mục biển báo ------------------------------------------------------

export interface Sign {
  id: number;
  code: string;
  raw: string;
  name_vi: string;
  name_en: string;
  group: string;
  group_name: string;
  description: string;
}

export interface SignGroup {
  group: string;
  group_name: string;
  color: string;
  count: number;
}

export interface SignsResponse {
  items: Sign[];
  total: number;
  groups: SignGroup[];
}

// ---- Model -----------------------------------------------------------------

export interface EvalMetrics {
  map50: number | null;
  map50_95: number | null;
  map75: number | null;
  ap_small: number | null;
  ap_medium: number | null;
  ap_large: number | null;
  ar100?: number | null;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  conf: number | null;
  n_images?: number | null;
  n_gt?: number | null;
  n_classes?: number | null;
}

export interface LatencyBlock {
  ms_mean?: number | null;
  ms_p50: number | null;
  ms_p95: number | null;
  fps: number | null;
  hardware?: string | null;
}

export type LatencyDevice = "gpu" | "gpu_fp16" | "cpu";
export type LatencyMap = Partial<Record<LatencyDevice, LatencyBlock | null>>;

export interface Provenance {
  author?: string | null;
  url?: string | null;
  license?: string | null;
}

export interface ModelInfo {
  id: string;
  name: string;
  arch: string;
  family: string;
  family_label: string;
  format: string;
  imgsz: number;
  source: "fine-tuned" | "external" | string;
  version: string;
  operating_conf: number | null;
  comparable: boolean;
  size_mb: number | null;
  params_m: number | null;
  metrics: (EvalMetrics & { split: string }) | null;
  latency: LatencyMap | null;
  provenance?: Provenance | null;
  note?: string | null;
  recommended: boolean;
  enabled: boolean;
  is_default: boolean;
  loaded: boolean;
}

// ---- Nhận diện / lịch sử ---------------------------------------------------

export type Box = [number, number, number, number];
export type Feedback = "correct" | "wrong";
export type RunKind = "image" | "compare" | "snapshot";
export type ReviewStatus = "auto" | "needs_review" | "reviewed";

export interface DetectionItem {
  id: number;
  class_id: number;
  class_code: string;
  name_vi: string;
  name_en: string;
  group: string;
  group_name: string;
  description: string;
  score: number;
  box: Box;
  trusted: boolean;
  feedback: Feedback | null;
}

export interface Run {
  id: number;
  user_id: number;
  username: string | null;
  kind: RunKind;
  compare_group: string | null;
  model_id: string;
  model_version: string;
  image_name: string;
  image_w: number;
  image_h: number;
  conf: number;
  iou: number;
  n_detections: number;
  latency_ms: number;
  review_status: ReviewStatus;
  created_at: string;
  image_url: string;
  items: DetectionItem[];
}

/** Model lỗi trong một lượt so sánh (FR-040): báo riêng, không làm mất kết quả của model khác. */
export interface CompareError {
  model_id: string;
  code: string;
  message: string;
}

export interface CompareResponse {
  compare_group: string;
  /** Chỉ gồm các model chạy thành công. */
  runs: Run[];
  /** Các model thất bại; nếu MỌI model đều lỗi, server trả envelope lỗi (5xx) thay vì 200. */
  errors?: CompareError[];
}

export interface HistoryQuery {
  page: number;
  page_size: number;
  model_id?: string;
  kind?: RunKind | "";
  review_status?: ReviewStatus | "";
  class_id?: number | null;
  /** Thời điểm UTC không kèm múi giờ (YYYY-MM-DDTHH:mm:ss) — xem lib/format.localDayToUtcParam. */
  date_from?: string;
  date_to?: string;
  /** Quản trị viên: true = chỉ lượt của chính mình (mặc định xem toàn hệ thống). */
  mine?: boolean;
}

// ---- Thời gian thực (WebSocket) -------------------------------------------

export interface LiveDetection {
  class_id: number;
  class_code: string;
  name_vi: string;
  name_en: string;
  group: string;
  group_name: string;
  score: number;
  box: Box;
  trusted: boolean;
}

export type RealtimeMessage =
  | { type: "ready"; model_id: string; conf: number; user: string }
  | { type: "result"; model_id?: string; latency_ms: number; image_w: number; image_h: number; detections: LiveDetection[] }
  | { type: "error"; code: string; message: string };

// ---- Thống kê ---------------------------------------------------------------

export interface StatsOverview {
  scope: "all" | "mine";
  total_runs: number;
  total_detections: number;
  avg_latency_ms: number;
  low_confidence_items: number;
  review: Record<ReviewStatus, number>;
  feedback: { correct: number; wrong: number; confirmed_precision: number | null };
  users: number | null;
  by_class: { class_id: number; code: string; name_vi: string; group: string; count: number; avg_score: number }[];
  by_group: { group: string; group_name: string; color: string; count: number }[];
  by_model: { model_id: string; runs: number; avg_latency_ms: number; avg_detections: number }[];
  by_day: { date: string; runs: number; detections: number }[];
}

// ---- Kết quả nghiên cứu ------------------------------------------------------

export interface DatasetClass {
  id: number;
  code: string;
  name_vi: string;
  group: string;
  boxes: number;
  train: number;
  val: number;
  test: number;
}

export interface DatasetSplit {
  images: number;
  boxes: number;
  scenes?: number | null;
  class_boxes?: number[] | null;
}

export interface DatasetStats {
  dataset?: string | null;
  version?: string | null;
  data_hash?: string | null;
  n_images: number;
  n_boxes: number;
  n_classes: number;
  n_scenes?: number | null;
  image_sizes?: Record<string, number> | null;
  validation?: {
    corrupt_images?: unknown[];
    missing_label_files?: unknown[];
    label_errors?: unknown[];
    n_label_errors?: number;
    exact_duplicate_images?: number;
    images_without_boxes?: number;
  } | null;
  box_side_px?: { min: number; p5: number; p25: number; median: number; p75: number; p95: number; max: number } | null;
  box_size_share?: { small_lt32: number; medium_32_96: number; large_ge96: number } | null;
  splits?: Partial<Record<"train" | "val" | "test", DatasetSplit>> | null;
  near_duplicate_pairs_across_splits?: Record<string, number> | null;
  classes?: DatasetClass[] | null;
  classes_missing_in?: Partial<Record<"train" | "val" | "test", string[]>> | null;
}

export interface TrainingCurves {
  epoch: number[];
  time_s?: (number | null)[] | null;
  train_box_loss?: (number | null)[] | null;
  train_cls_loss?: (number | null)[] | null;
  train_loss?: (number | null)[] | null;
  val_box_loss?: (number | null)[] | null;
  val_cls_loss?: (number | null)[] | null;
  val_precision?: (number | null)[] | null;
  val_recall?: (number | null)[] | null;
  val_map50?: (number | null)[] | null;
  val_map50_95?: (number | null)[] | null;
}

export type CurveKey = Exclude<keyof TrainingCurves, "epoch" | "time_s">;

export interface TrainInfo {
  epochs_max?: number | null;
  epochs_ran?: number | null;
  best_epoch?: number | null;
  duration_min?: number | null;
  batch?: number | null;
  seed?: number | null;
  train_args?: Record<string, unknown> | null;
  started?: string | null;
  finished?: string | null;
}

export interface Experiment {
  id: string;
  arch: string;
  family?: string | null;
  family_label: string | null;
  imgsz: number | null;
  source: "fine-tuned" | "external" | string;
  comparable: boolean;
  role: "baseline" | "reference" | string | null;
  parent: string | null;
  hypothesis: string | null;
  pretrained?: string | null;
  size_mb: number | null;
  params_m: number | null;
  gflops: number | null;
  val: EvalMetrics | null;
  test: EvalMetrics | null;
  latency: LatencyMap | null;
  curves: TrainingCurves | null;
  figures: Record<string, string> | null;
  train: TrainInfo | null;
  provenance?: Provenance | null;
  note?: string | null;
}

export interface PerClassRow {
  id?: string | number;
  code: string;
  name_vi: string;
  group: string;
  n_gt: number | null;
  ap50: number | null;
  ap50_95: number | null;
  precision: number | null;
  recall: number | null;
}

export interface DeploymentRow {
  model_id: string;
  variant?: string | null;
  arch?: string | null;
  format: string;
  device: string;
  precision: string | null;
  imgsz?: number | null;
  size_mb: number | null;
  ms_p50: number | null;
  ms_p95?: number | null;
  fps: number | null;
  hardware?: string | null;
  map50: number | null;
  map50_95: number | null;
}

export interface Finding {
  text: string;
  compare?: string[];
  metric?: string;
  split?: string;
  from?: number | null;
  to?: number | null;
  delta?: number | null;
  recommended?: string;
}

/** Một model trong thực nghiệm "tắt lật ngang" (summary.direction_study.models[id]). */
export interface DirectionStudyModel {
  directional_map50_95: number | null;
  n_directional_in_split: number | null;
  other_map50_95: number | null;
  n_other_in_split: number | null;
  mirror_swaps: Record<string, number> | null;
  mirror_swaps_total: number | null;
  per_class_directional: Record<string, number> | null;
}

/** H1: tắt lật ngang có giúp các biển có hướng không (model gốc so với model fliplr = 0). */
export interface DirectionStudy {
  split: string;
  baseline: string;
  ablation: string;
  directional_classes?: string[] | null;
  mirror_pairs?: string[][] | null;
  models: Record<string, DirectionStudyModel>;
  delta_directional?: number | null;
  delta_other?: number | null;
  note?: string | null;
}

export interface LeakageSide {
  model_id: string;
  val: EvalMetrics | null;
  test: EvalMetrics | null;
  near_duplicate_pairs?: Record<string, number> | number | null;
}

/** Cùng model, chia theo cảnh so với chia ngẫu nhiên theo ảnh (đo mức rò rỉ khung hình gần trùng). */
export interface LeakageStudy {
  scene_split: LeakageSide;
  random_split: LeakageSide;
  note?: string | null;
}

export interface ExperimentSummary {
  generated_at?: string | null;
  project?: string | null;
  dataset?: DatasetStats | null;
  environment?: Record<string, string | number | boolean | null> | null;
  leakage_study?: LeakageStudy | null;
  direction_study?: DirectionStudy | null;
  selection_rule?: string | null;
  recommended: string | null;
  experiments: Experiment[];
  per_class: Record<string, { split: string; rows: PerClassRow[] }> | null;
  deployment: DeploymentRow[] | null;
  findings: Finding[] | null;
  notes: string[] | null;
}

export interface Health {
  status: string;
  version: string;
  /** "ok" khi truy vấn được CSDL; server trả 503 khi CSDL hỏng. */
  db?: string | null;
  /** Thiết bị suy luận: "cpu", "0" (GPU đầu tiên)… */
  device?: string | null;
  cuda_available?: boolean | null;
  models: number;
  models_loaded: string[];
}
