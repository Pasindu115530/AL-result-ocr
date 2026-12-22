"use client";

import { useState } from "react";
import { Search, Trash2, Loader2 } from "lucide-react";
import type { StudentResult } from "@/lib/types";

interface ResultsTableProps {
  results: StudentResult[];
  onDeleteResult?: (id: string) => Promise<void> | void;
}

export default function ResultsTable({ results, onDeleteResult }: ResultsTableProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDelete = async (student: StudentResult) => {
    if (!onDeleteResult) return;
    setDeletingId(student.id);
    try {
      await onDeleteResult(student.id);
    } finally {
      setDeletingId(null);
    }
  };

  const filteredResults = results.filter((student) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      (student.student_name || "").toLowerCase().includes(q) ||
      (student.index_number || "").toLowerCase().includes(q) ||
      (student.nic_number || "").toLowerCase().includes(q) ||
      (student.district || "").toLowerCase().includes(q) ||
      (student.subject_1 || "").toLowerCase().includes(q) ||
      (student.subject_2 || "").toLowerCase().includes(q) ||
      (student.subject_stream || "").toLowerCase().includes(q) ||
      (student.ict_grade || "").toLowerCase().includes(q)
    );
  });

  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-xs">
      <div className="flex flex-col justify-between gap-3 border-b border-slate-200 p-4 sm:flex-row sm:items-center">
        <div className="relative w-full sm:max-w-xs">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search name, NIC, index, subject..."
            className="w-full rounded-lg border border-slate-200 py-2 pr-3 pl-9 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <p className="text-xs font-medium text-slate-500">
          Showing {filteredResults.length} of {results.length} records
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-3 py-3">#</th>
              <th className="px-3 py-3">Name</th>
              <th className="px-3 py-3">NIC</th>
              <th className="px-3 py-3">Index</th>
              <th className="px-3 py-3">ICT</th>
              <th className="px-3 py-3">Subject 1</th>
              <th className="px-3 py-3">Mark 1</th>
              <th className="px-3 py-3">Subject 2</th>
              <th className="px-3 py-3">Mark 2</th>
              <th className="px-3 py-3">Island Rank</th>
              <th className="px-3 py-3">District Rank</th>
              <th className="px-3 py-3">District</th>
              <th className="px-3 py-3">Z-Score</th>
              <th className="px-3 py-3">Subject Stream</th>
              {onDeleteResult && <th className="px-3 py-3 text-right">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filteredResults.length === 0 ? (
              <tr>
                <td
                  colSpan={onDeleteResult ? 15 : 14}
                  className="px-4 py-10 text-center text-sm text-slate-500"
                >
                  No extracted results yet. Upload result sheets to get started.
                </td>
              </tr>
            ) : (
              filteredResults.map((student, index) => (
                <tr key={student.id} className="hover:bg-slate-50/70">
                  <td className="px-3 py-3 text-xs text-slate-500">
                    {index + 1}
                  </td>
                  <td className="px-3 py-3 font-medium text-slate-900">
                    {student.student_name || "—"}
                  </td>
                  <td className="px-3 py-3 font-mono text-xs text-slate-700">
                    {student.nic_number || "—"}
                  </td>
                  <td className="px-3 py-3 font-mono text-xs text-slate-700">
                    {student.index_number || "—"}
                  </td>
                  <td className="px-3 py-3">
                    {student.ict_grade ? (
                      <span className="inline-flex rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-700">
                        {student.ict_grade}
                      </span>
                    ) : (
                      <span className="text-xs text-slate-400">N/A</span>
                    )}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.subject_1 || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs font-medium text-slate-700">
                    {student.mark_1 || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.subject_2 || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs font-medium text-slate-700">
                    {student.mark_2 || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.island_rank || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.district_rank || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.district || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.z_score || "—"}
                  </td>
                  <td className="px-3 py-3 text-xs text-slate-700">
                    {student.subject_stream || "—"}
                  </td>
                  {onDeleteResult && (
                    <td className="px-3 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(student)}
                        disabled={deletingId === student.id}
                        className="inline-flex items-center gap-1 rounded-md border border-red-200 bg-white px-2 py-1 text-xs font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                        title="Delete this result and screenshot"
                      >
                        {deletingId === student.id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Trash2 className="h-3.5 w-3.5" />
                        )}
                        Delete
                      </button>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
