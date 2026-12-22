"use client";

import { useEffect, useRef, useState } from "react";
import {
  UploadCloud,
  FileImage,
  X,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Camera,
  Trash2,
} from "lucide-react";
import {
  deleteResult,
  getWatchStatus,
  startScreenshotWatch,
  stopScreenshotWatch,
  uploadResultImages,
} from "@/lib/api";
import type {
  UploadResponse,
  UploadResultItem,
  WatchStatus,
} from "@/lib/types";

interface UploadSectionProps {
  onUploadComplete: () => void;
}

function isErrorItem(
  item: UploadResultItem
): item is { filename: string; error: string } {
  return "error" in item;
}

export default function UploadSection({
  onUploadComplete,
}: UploadSectionProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResponse, setUploadResponse] = useState<UploadResponse | null>(
    null
  );
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [watchStatus, setWatchStatus] = useState<WatchStatus | null>(null);
  const [isTogglingWatch, setIsTogglingWatch] = useState(false);
  const [deletedEventIds, setDeletedEventIds] = useState<Set<string>>(new Set());
  const lastProcessedCountRef = useRef<number>(0);

  const handleUndoWatchResult = async (resultId: string) => {
    try {
      await deleteResult(resultId);
      setDeletedEventIds((prev) => new Set(prev).add(resultId));
      onUploadComplete();
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Failed to delete screenshot result."
      );
    }
  };

  useEffect(() => {
    let mounted = true;
    getWatchStatus()
      .then((status) => {
        if (!mounted) return;
        setWatchStatus(status);
        lastProcessedCountRef.current = status.processed_count;
      })
      .catch(() => {
        // Ignore initial status error if backend is starting
      });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!watchStatus?.active) return;
    const interval = window.setInterval(async () => {
      try {
        const status = await getWatchStatus();
        setWatchStatus(status);
        if (status.processed_count > lastProcessedCountRef.current) {
          lastProcessedCountRef.current = status.processed_count;
          onUploadComplete();
        }
      } catch {
        // Ignore transient polling errors
      }
    }, 2000);
    return () => window.clearInterval(interval);
  }, [watchStatus?.active, onUploadComplete]);

  const handleToggleWatch = async () => {
    setIsTogglingWatch(true);
    setErrorMessage(null);
    try {
      const nextStatus = watchStatus?.active
        ? await stopScreenshotWatch()
        : await startScreenshotWatch();
      setWatchStatus(nextStatus);
      lastProcessedCountRef.current = nextStatus.processed_count;
    } catch (err) {
      setErrorMessage(
        err instanceof Error
          ? err.message
          : "Failed to toggle Auto Screenshot Mode."
      );
    } finally {
      setIsTogglingWatch(false);
    }
  };

  const addFiles = (fileList: FileList | null) => {
    if (!fileList) return;
    const incoming = Array.from(fileList).filter((f) =>
      /\.(jpe?g|png)$/i.test(f.name)
    );
    setSelectedFiles((prev) => [...prev, ...incoming]);
    setErrorMessage(null);
  };

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) return;
    setIsUploading(true);
    setErrorMessage(null);
    setUploadResponse(null);

    try {
      const response = await uploadResultImages(selectedFiles);
      setUploadResponse(response);
      setSelectedFiles([]);
      onUploadComplete();
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Failed to upload images."
      );
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Upload Result Sheets
          </h2>
          <p className="text-sm text-slate-500">
            Upload JPG or PNG screenshots/scans of A/L result sheets (max 10 MB
            each).
          </p>
        </div>

        <button
          type="button"
          onClick={handleToggleWatch}
          disabled={isTogglingWatch}
          className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 text-sm font-medium transition-colors ${
            watchStatus?.active
              ? "border-emerald-300 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
              : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
          } disabled:opacity-60`}
        >
          {isTogglingWatch ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Camera className="h-4 w-4" />
          )}
          <span>
            {watchStatus?.active
              ? "Auto Screenshot Mode: ON"
              : "Auto Screenshot Mode: OFF"}
          </span>
          {watchStatus?.active && (
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          )}
        </button>
      </div>

      {watchStatus?.active && (
        <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-sm text-emerald-900">
          <div className="flex items-center gap-2 font-medium">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500 animate-pulse" />
            <span>Listening for PC screenshots...</span>
          </div>
          <p className="mt-1 text-xs text-emerald-800">
            Take a screenshot with{" "}
            <kbd className="rounded border border-emerald-300 bg-white px-1.5 py-0.5 font-mono text-[11px]">
              Win + Shift + S
            </kbd>{" "}
            or{" "}
            <kbd className="rounded border border-emerald-300 bg-white px-1.5 py-0.5 font-mono text-[11px]">
              Win + PrtScn
            </kbd>
            . It will automatically upload, extract OCR, and update the results
            table.
          </p>
          {watchStatus.recent_events.length > 0 && (
            <div className="mt-3 space-y-1 border-t border-emerald-200/80 pt-2">
              {watchStatus.recent_events.slice(0, 4).map((ev, i) => (
                <div
                  key={`${ev.timestamp}-${ev.filename}-${i}`}
                  className="flex items-center justify-between text-xs"
                >
                  <span
                    className={
                      ev.status === "success"
                        ? "text-emerald-800"
                        : ev.status === "duplicate"
                        ? "text-amber-700"
                        : "text-red-700"
                    }
                  >
                    {ev.status === "success" ? "✓" : ev.status === "duplicate" ? "•" : "✕"}{" "}
                    {ev.message}
                  </span>
                  <div className="flex items-center gap-2">
                    {ev.status === "success" && ev.result_id && (
                      deletedEventIds.has(ev.result_id) ? (
                        <span className="text-[11px] text-slate-500">Deleted</span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleUndoWatchResult(ev.result_id!)}
                          className="inline-flex items-center gap-1 rounded border border-red-200 bg-white px-1.5 py-0.5 text-[11px] font-medium text-red-600 hover:bg-red-50"
                          title="Delete this screenshot result"
                        >
                          <Trash2 className="h-3 w-3" />
                          Delete
                        </button>
                      )
                    )}
                    <span className="text-emerald-700/70">{ev.timestamp}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          addFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
          isDragging
            ? "border-indigo-500 bg-indigo-50/50"
            : "border-slate-300 bg-slate-50/60 hover:border-indigo-400 hover:bg-slate-50"
        }`}
      >
        <UploadCloud className="h-10 w-10 text-indigo-500" />
        <p className="mt-3 text-sm font-medium text-slate-700">
          Drag and drop result images here, or click to browse
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Supports .jpg, .jpeg, .png
        </p>
        <input
          ref={inputRef}
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          multiple
          className="hidden"
          onChange={(e) => {
            addFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {selectedFiles.length > 0 && (
        <div className="mt-4 space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-slate-700">
              Selected files ({selectedFiles.length})
            </p>
            <button
              type="button"
              onClick={handleUpload}
              disabled={isUploading}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
            >
              {isUploading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing OCR...
                </>
              ) : (
                "Upload & Extract"
              )}
            </button>
          </div>

          <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200">
            {selectedFiles.map((file, idx) => (
              <li
                key={`${file.name}-${idx}`}
                className="flex items-center justify-between px-3 py-2 text-sm"
              >
                <span className="flex items-center gap-2 truncate text-slate-700">
                  <FileImage className="h-4 w-4 shrink-0 text-slate-400" />
                  <span className="truncate">{file.name}</span>
                  <span className="text-xs text-slate-400">
                    ({(file.size / 1024).toFixed(1)} KB)
                  </span>
                </span>
                <button
                  type="button"
                  onClick={() => removeFile(idx)}
                  disabled={isUploading}
                  className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                  aria-label={`Remove ${file.name}`}
                >
                  <X className="h-4 w-4" />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {errorMessage && (
        <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {uploadResponse && (
        <div className="mt-4 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm font-medium text-slate-800">
            Processed {uploadResponse.total_uploaded} file(s)
          </p>
          <ul className="space-y-1.5 text-sm">
            {uploadResponse.results.map((item, idx) =>
              isErrorItem(item) ? (
                <li
                  key={idx}
                  className="flex items-center gap-2 text-red-600"
                >
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>
                    {item.filename}: {item.error}
                  </span>
                </li>
              ) : (
                <li
                  key={item.id}
                  className="flex items-center gap-2 text-emerald-700"
                >
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>
                    {item.image_name || "Image"} —{" "}
                    {item.student_name || "Unknown Student"} (ICT:{" "}
                    {item.ict_grade ?? "N/A"})
                  </span>
                </li>
              )
            )}
          </ul>
        </div>
      )}
    </section>
  );
}
