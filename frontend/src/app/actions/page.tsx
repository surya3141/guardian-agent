"use client";

import { useEffect, useState } from "react";
import { formatDate, statusColor, riskColor } from "@/lib/utils";

interface Action {
  id: string;
  agent_id: string;
  action_type: string;
  description: string | null;
  status: string;
  risk_score: number | null;
  risk_level: string | null;
  created_at: string;
}

export default function ActionsPage() {
  const [actions, setActions] = useState<Action[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("guardian_token");
    if (!token) { setLoading(false); return; }
    fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/actions`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then((data) => { setActions(data.items); setTotal(data.total); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const handleScore = async (id: string) => {
    const token = localStorage.getItem("guardian_token");
    if (!token) return;
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/actions/${id}/score`,
        { method: "POST", headers: { Authorization: `Bearer ${token}` } }
      );
      const updated = await res.json();
      setActions((prev) => prev.map((a) => (a.id === id ? updated : a)));
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Agent Actions</h1>
        <span className="text-sm text-gray-500">{total} total</span>
      </div>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 text-left text-xs text-gray-500 uppercase tracking-wider">
              <th className="px-4 py-3">Agent</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Risk</th>
              <th className="px-4 py-3">Score</th>
              <th className="px-4 py-3">Time</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {actions.map((a) => (
              <tr key={a.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 font-mono text-xs">{a.agent_id}</td>
                <td className="px-4 py-3">{a.action_type}</td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(a.status)}`}>
                    {a.status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  {a.risk_level && (
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${riskColor(a.risk_level)}`}>
                      {a.risk_level}
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 font-mono">
                  {a.risk_score !== null ? a.risk_score.toFixed(2) : "—"}
                </td>
                <td className="px-4 py-3 text-gray-500 text-xs">{formatDate(a.created_at)}</td>
                <td className="px-4 py-3">
                  {a.status === "pending" && (
                    <button
                      onClick={() => handleScore(a.id)}
                      className="px-2 py-1 bg-guardian-600 text-white text-xs rounded hover:bg-guardian-700 transition"
                    >
                      Score
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {loading && <div className="p-6 text-center text-gray-400">Loading...</div>}
        {!loading && actions.length === 0 && (
          <div className="p-6 text-center text-gray-400">No actions recorded yet.</div>
        )}
      </div>
    </div>
  );
}
