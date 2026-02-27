"use client";

import { useEffect, useState } from "react";

interface Summary {
  total_actions: number;
  blocked_actions: number;
  reviewed_actions: number;
  rewritten_actions: number;
  allowed_actions: number;
  pending_approvals: number;
  active_policies: number;
  avg_risk_score: number | null;
  risk_distribution: Record<string, number>;
}

const PLACEHOLDER: Summary = {
  total_actions: 0,
  blocked_actions: 0,
  reviewed_actions: 0,
  rewritten_actions: 0,
  allowed_actions: 0,
  pending_approvals: 0,
  active_policies: 0,
  avg_risk_score: null,
  risk_distribution: { low: 0, medium: 0, high: 0, critical: 0 },
};

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary>(PLACEHOLDER);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("guardian_token");
    if (!token) {
      setLoading(false);
      return;
    }
    fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/analytics/summary`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then(setSummary)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard label="Total Actions" value={summary.total_actions} color="bg-slate-100" />
        <StatCard label="Blocked" value={summary.blocked_actions} color="bg-red-50 text-red-700" />
        <StatCard label="In Review" value={summary.reviewed_actions} color="bg-amber-50 text-amber-700" />
        <StatCard label="Allowed" value={summary.allowed_actions} color="bg-green-50 text-green-700" />
        <StatCard label="Rewritten" value={summary.rewritten_actions} color="bg-blue-50 text-blue-700" />
        <StatCard label="Pending Approvals" value={summary.pending_approvals} color="bg-purple-50 text-purple-700" />
        <StatCard label="Active Policies" value={summary.active_policies} color="bg-indigo-50 text-indigo-700" />
        <StatCard
          label="Avg Risk Score"
          value={summary.avg_risk_score !== null ? summary.avg_risk_score.toFixed(2) : "—"}
          color="bg-orange-50 text-orange-700"
        />
      </div>

      {/* Risk Distribution */}
      <div className="bg-white rounded-xl shadow p-6">
        <h2 className="text-lg font-semibold mb-4">Risk Distribution</h2>
        <div className="flex gap-4">
          {Object.entries(summary.risk_distribution).map(([level, count]) => (
            <div key={level} className="flex-1">
              <div className="text-center">
                <div className={`text-2xl font-bold ${riskTextColor(level)}`}>{count}</div>
                <div className="text-xs text-gray-500 capitalize mt-1">{level}</div>
              </div>
              <div className="mt-2 h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full ${riskBarColor(level)}`}
                  style={{
                    width: `${summary.total_actions > 0 ? (count / summary.total_actions) * 100 : 0}%`,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {loading && (
        <div className="mt-8 text-center text-gray-400">Loading...</div>
      )}
    </div>
  );
}

function StatCard({ label, value, color }: { label: string; value: number | string; color: string }) {
  return (
    <div className={`rounded-xl p-5 card-hover ${color}`}>
      <div className="text-sm font-medium opacity-70">{label}</div>
      <div className="text-3xl font-bold mt-1">{value}</div>
    </div>
  );
}

function riskTextColor(level: string) {
  switch (level) {
    case "critical": return "text-red-600";
    case "high": return "text-orange-600";
    case "medium": return "text-yellow-600";
    case "low": return "text-green-600";
    default: return "text-gray-600";
  }
}

function riskBarColor(level: string) {
  switch (level) {
    case "critical": return "bg-red-500";
    case "high": return "bg-orange-500";
    case "medium": return "bg-yellow-500";
    case "low": return "bg-green-500";
    default: return "bg-gray-400";
  }
}
