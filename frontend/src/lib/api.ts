import type {
  DashboardStats,
  ResultsResponse,
  RosterStatus,
  UploadResponse,
  WatchStatus,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) {
        message =
          typeof data.detail === "string"
            ? data.detail
            : JSON.stringify(data.detail);
      }
    } catch {
      // ignore JSON parse error
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export async function fetchDashboard(): Promise<DashboardStats> {
  const res = await fetch(`${API_BASE_URL}/api/dashboard`, {
    cache: "no-store",
  });
  return handleResponse<DashboardStats>(res);
}

export async function fetchResults(): Promise<ResultsResponse> {
  const res = await fetch(`${API_BASE_URL}/api/results`, {
    cache: "no-store",
  });
  return handleResponse<ResultsResponse>(res);
}

export async function uploadResultImages(files: File[]): Promise<UploadResponse> {
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  const res = await fetch(`${API_BASE_URL}/api/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse<UploadResponse>(res);
}

export async function clearAllResults(): Promise<{ message: string }> {
  const res = await fetch(`${API_BASE_URL}/api/results`, {
    method: "DELETE",
  });
  return handleResponse<{ message: string }>(res);
}

export async function deleteResult(id: string): Promise<{ message: string; id: string }> {
  const res = await fetch(`${API_BASE_URL}/api/results/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  return handleResponse<{ message: string; id: string }>(res);
}

export function getExportUrl(): string {
  return `${API_BASE_URL}/api/export`;
}

export async function getWatchStatus(): Promise<WatchStatus> {
  const res = await fetch(`${API_BASE_URL}/api/watch/status`, {
    cache: "no-store",
  });
  return handleResponse<WatchStatus>(res);
}

export async function startScreenshotWatch(): Promise<WatchStatus> {
  const res = await fetch(`${API_BASE_URL}/api/watch/start`, {
    method: "POST",
  });
  return handleResponse<WatchStatus>(res);
}

export async function stopScreenshotWatch(): Promise<WatchStatus> {
  const res = await fetch(`${API_BASE_URL}/api/watch/stop`, {
    method: "POST",
  });
  return handleResponse<WatchStatus>(res);
}

export async function getRosterStatus(): Promise<RosterStatus> {
  const res = await fetch(`${API_BASE_URL}/api/roster/status`, {
    cache: "no-store",
  });
  return handleResponse<RosterStatus>(res);
}

export async function uploadRosterFile(file: File): Promise<RosterStatus> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/roster/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse<RosterStatus>(res);
}

export async function clearRoster(): Promise<{ message: string }> {
  const res = await fetch(`${API_BASE_URL}/api/roster`, {
    method: "DELETE",
  });
  return handleResponse<{ message: string }>(res);
}

export function getMissingRosterExportUrl(): string {
  return `${API_BASE_URL}/api/roster/export-missing`;
}
