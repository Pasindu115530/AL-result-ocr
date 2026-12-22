"use client";

import { useCallback, useEffect, useState } from "react";
import { Users, Award, FileWarning } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";
import StatCard from "@/components/StatCard";
import UploadSection from "@/components/UploadSection";
import ResultsTable from "@/components/ResultsTable";
import RosterTracker from "@/components/RosterTracker";
import { clearAllResults, deleteResult, fetchDashboard, fetchResults } from "@/lib/api";
import type { DashboardStats, NavTab, StudentResult } from "@/lib/types";

const PAGE_META: Record<NavTab, { title: string; subtitle: string }> = {
  dashboard: {
    title: "Dashboard",
    subtitle: "Overview of extracted Sri Lankan A/L ICT results and grade distribution",
  },
  upload: {
    title: "Upload Result Sheets",
    subtitle: "Batch upload result images for OCR extraction",
  },
  results: {
    title: "Extracted Results",
    subtitle: "View extracted student records and export to Excel",
  },
};

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<NavTab>("dashboard");
  const [dashboard, setDashboard] = useState<DashboardStats | null>(null);
  const [results, setResults] = useState<StudentResult[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isClearing, setIsClearing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [dashboardData, resultsData] = await Promise.all([
        fetchDashboard(),
        fetchResults(),
      ]);
      setDashboard(dashboardData);
      setResults(resultsData.results);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the backend API."
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleClearAll = async () => {
    if (!window.confirm("Are you sure you want to clear all extracted results?")) {
      return;
    }
    setIsClearing(true);
    setError(null);
    try {
      await clearAllResults();
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to clear results."
      );
    } finally {
      setIsClearing(false);
    }
  };

  const handleDeleteResult = async (id: string) => {
    setError(null);
    try {
      await deleteResult(id);
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to delete result."
      );
    }
  };

  const grades = dashboard?.grades ?? { A: 0, B: 0, C: 0, S: 0, F: 0 };

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      <Sidebar activeTab={activeTab} onSelectTab={setActiveTab} />

      <div className="flex flex-1 flex-col">
        <Header
          title={PAGE_META[activeTab].title}
          subtitle={PAGE_META[activeTab].subtitle}
          onRefresh={loadData}
          onClearAll={handleClearAll}
          isRefreshing={isLoading}
          isClearing={isClearing}
        />

        <main className="flex-1 space-y-6 p-6">
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {activeTab === "dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <StatCard
                  title="Total Results"
                  value={dashboard?.total_results ?? 0}
                  subtitle="All uploaded sheets"
                  icon={Users}
                  accent="indigo"
                />
                <StatCard
                  title="ICT Students"
                  value={dashboard?.ict_students ?? 0}
                  subtitle="Valid ICT grade found"
                  icon={Award}
                  accent="emerald"
                />
                <StatCard
                  title="Non-ICT Students"
                  value={dashboard?.non_ict_students ?? 0}
                  subtitle="No ICT subject detected"
                  icon={FileWarning}
                  accent="slate"
                />
              </div>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h2 className="text-base font-semibold text-slate-900">
                  ICT Grade Distribution
                </h2>
                <div className="mt-4 grid grid-cols-5 gap-3">
                  {(["A", "B", "C", "S", "F"] as const).map((grade) => (
                    <div
                      key={grade}
                      className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-center"
                    >
                      <p className="text-xs font-semibold uppercase text-slate-500">
                        Grade {grade}
                      </p>
                      <p className="mt-1 text-2xl font-bold text-slate-900">
                        {grades[grade]}
                      </p>
                    </div>
                  ))}
                </div>
              </section>

              <UploadSection onUploadComplete={loadData} />
              <RosterTracker resultsCount={results.length} />
              <ResultsTable results={results} onDeleteResult={handleDeleteResult} />
            </>
          )}

          {activeTab === "upload" && (
            <>
              <UploadSection onUploadComplete={loadData} />
              <RosterTracker resultsCount={results.length} />
            </>
          )}

          {activeTab === "results" && (
            <ResultsTable results={results} onDeleteResult={handleDeleteResult} />
          )}
        </main>
      </div>
    </div>
  );
}
