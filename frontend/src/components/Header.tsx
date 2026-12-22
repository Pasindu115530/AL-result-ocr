"use client";

import { Download, RefreshCw, Trash2 } from "lucide-react";
import { getExportUrl } from "@/lib/api";

interface HeaderProps {
  title: string;
  subtitle: string;
  onRefresh: () => void;
  onClearAll: () => void;
  isRefreshing: boolean;
  isClearing: boolean;
}

export default function Header({
  title,
  subtitle,
  onRefresh,
  onClearAll,
  isRefreshing,
  isClearing,
}: HeaderProps) {
  return (
    <header className="flex flex-col justify-between gap-4 border-b border-slate-200 bg-white px-6 py-4 sm:flex-row sm:items-center">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
        <p className="text-sm text-slate-500">{subtitle}</p>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing || isClearing}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw
            className={`h-4 w-4 ${isRefreshing ? "animate-spin" : ""}`}
          />
          Refresh
        </button>

        <button
          type="button"
          onClick={onClearAll}
          disabled={isClearing || isRefreshing}
          className="inline-flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-sm font-medium text-red-700 transition-colors hover:bg-red-100 disabled:opacity-50"
        >
          <Trash2 className="h-4 w-4" />
          {isClearing ? "Clearing..." : "Clear Data"}
        </button>

        <a
          href={getExportUrl()}
          download
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-700"
        >
          <Download className="h-4 w-4" />
          Export Excel
        </a>
      </div>
    </header>
  );
}
