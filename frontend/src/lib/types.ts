export type IctGrade = "A" | "B" | "C" | "S" | "F" | string | null;

export interface StudentResult {
  id: string;
  image_name?: string;
  student_name: string | null;
  index_number: string | null;
  nic_number: string | null;
  examination_year: string | null;
  subject_stream: string | null;
  z_score: string | null;
  district_rank: string | null;
  island_rank: string | null;
  district?: string | null;
  ict_grade: IctGrade;
  subject_1?: string | null;
  mark_1?: string | null;
  subject_2?: string | null;
  mark_2?: string | null;
  has_ict: boolean;
  raw_text?: string;
}

export interface UploadErrorItem {
  filename: string;
  error: string;
}

export type UploadResultItem = StudentResult | UploadErrorItem;

export interface UploadResponse {
  total_uploaded: number;
  results: UploadResultItem[];
}

export interface ResultsResponse {
  total: number;
  ict_students: number;
  results: StudentResult[];
}

export interface DashboardStats {
  total_results: number;
  ict_students: number;
  non_ict_students: number;
  grades: {
    A: number;
    B: number;
    C: number;
    S: number;
    F: number;
  };
}

export type NavTab = "dashboard" | "upload" | "results";

export interface WatchEvent {
  status: "success" | "duplicate" | "error";
  message: string;
  filename: string;
  student_name?: string | null;
  result_id?: string | null;
  timestamp: string;
}

export interface WatchStatus {
  active: boolean;
  processed_count: number;
  watch_dir: string;
  clipboard_supported: boolean;
  last_event: WatchEvent | null;
  recent_events: WatchEvent[];
}

export interface RosterStatus {
  loaded: boolean;
  filename: string | null;
  nic_column: string | null;
  total_students: number;
  matched_count: number;
  null_nic_count: number;
  missing_ss_count: number;
}
