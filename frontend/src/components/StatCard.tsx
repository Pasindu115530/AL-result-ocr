import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon: LucideIcon;
  accent?: "indigo" | "emerald" | "amber" | "slate";
}

const ACCENT_STYLES: Record<
  NonNullable<StatCardProps["accent"]>,
  { bg: string; icon: string }
> = {
  indigo: { bg: "bg-indigo-50", icon: "text-indigo-600" },
  emerald: { bg: "bg-emerald-50", icon: "text-emerald-600" },
  amber: { bg: "bg-amber-50", icon: "text-amber-600" },
  slate: { bg: "bg-slate-100", icon: "text-slate-600" },
};

export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "indigo",
}: StatCardProps) {
  const styles = ACCENT_STYLES[accent];

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="mt-2 text-3xl font-semibold tracking-tight text-slate-900">
            {value}
          </p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
          )}
        </div>
        <div className={`rounded-lg p-2.5 ${styles.bg}`}>
          <Icon className={`h-5 w-5 ${styles.icon}`} />
        </div>
      </div>
    </div>
  );
}
