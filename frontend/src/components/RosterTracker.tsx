"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  FileSpreadsheet,
  Download,
  Upload,
  Trash2,
  Loader2,
  AlertCircle,
} from "lucide-react";
import {
  clearRoster,
  getMissingRosterExportUrl,
  getRosterStatus,
  uploadRosterFile,
} from "@/lib/api";
import type { RosterStatus } from "@/lib/types";

interface RosterTrackerProps {
  resultsCount: number;
}

export default function RosterTracker({ resultsCount }: RosterTrackerProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [status, setStatus] = useState<RosterStatus | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isClearing, setIsClearing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshStatus = useCallback(async () => {
    try {
      const data = await getRosterStatus();
      setStatus(data);
    } catch {
      // Ignore if backend is starting
    }
  }, []);

  useEffect(() => {
    refreshStatus();
  }, [refreshStatus, resultsCount]);

  const handleFileChange = async (file: File | undefined) => {
    if (!file) return;
    setIsUploading(true);
    setError(null);
    try {
      const next = await uploadRosterFile(file);
      setStatus(next);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to upload student sheet."
      );
    } finally {
      setIsUploading(false);
    }
  };

  const handleClear = async () => {
    setIsClearing(true);
    setError(null);
    try {
      await clearRoster();
      await refreshStatus();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to clear student sheet."
      );
    } finally {
      setIsClearing(false);
    }
  };

  const totalPending =
    (status?.null_nic_count ?? 0) + (status?.missing_ss_count ?? 0);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <FileSpreadsheet className="h-4 w-4 text-indigo-600" />
            Student Sheet Tracker (Null NIC &amp; Missing SS)
          </h2>
          <p className="text-sm text-slate-500">
            Upload your student Excel/CSV sheet to track who has a null{" "}
            <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">
              id_number
            </code>{" "}
            or no screenshot yet, and download them as a separate Excel file.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".xlsx,.xlsm,.csv"
            className="hidden"
            onChange={(e) => {
              handleFileChange(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            {isUploading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Upload className="h-4 w-4" />
            )}
            <span>{status?.loaded ? "Replace Sheet" : "Upload Excel / CSV"}</span>
          </button>

          {status?.loaded && (
            <>
              <a
                href={getMissingRosterExportUrl()}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"
              >
                <Download className="h-4 w-4" />
                <span>Download Missing Excel ({totalPending})</span>
              </a>

              <button
                type="button"
                onClick={handleClear}
                disabled={isClearing}
                className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-60"
                title="Remove uploaded student sheet"
              >
                {isClearing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Trash2 className="h-4 w-4" />
                )}
              </button>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {status?.loaded && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
            <span>
              Loaded file:{" "}
              <strong className="text-slate-800">{status.filename}</strong>
            </span>
            {status.nic_column ? (
              <span>
                NIC column:{" "}
                <code className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">
                  {status.nic_column}
                </code>
              </span>
            ) : (
              <span className="text-amber-600">
                Warning: No NIC/id_number column detected
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-xs font-medium text-slate-500">
                Total in Sheet
              </p>
              <p className="mt-1 text-xl font-bold text-slate-900">
                {status.total_students}
              </p>
            </div>
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3">
              <p className="text-xs font-medium text-emerald-700">
                Screenshot Matched
              </p>
              <p className="mt-1 text-xl font-bold text-emerald-800">
                {status.matched_count}
              </p>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50/70 p-3">
              <p className="text-xs font-medium text-amber-700">
                Null ID Number
              </p>
              <p className="mt-1 text-xl font-bold text-amber-800">
                {status.null_nic_count}
              </p>
            </div>
            <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3">
              <p className="text-xs font-medium text-rose-700">
                No Screenshot Yet
              </p>
              <p className="mt-1 text-xl font-bold text-rose-800">
                {status.missing_ss_count}
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
