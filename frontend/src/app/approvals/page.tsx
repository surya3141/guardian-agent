"use client";

import { useEffect, useState } from "react";
import { formatDate } from "@/lib/utils";

interface Approval {
  id: string;
  action_id: string;
  reviewer_id: string | null;
  status: string;
  reason: string | null;
  decided_at: string | null;
  created_at: string;
}

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true);

  const token = typeof window !== "undefined" ? localStorage.getItem("guardian_token") : null;
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const fetchApprovals = () => {
    if (!token) { setLoading(false); return; }
    fetch(`${apiBase}/api/v1/approvals/pending`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.json())
      .then((data) => setApprovals(data.items))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(fetchApprovals, []);

  const handleDecide = async (id: string, decision: "approved" | "rejected") => {
    if (!token) return;
    const reason = decision === "rejected" ? prompt("Rejection reason:") : null;
    await fetch(`${apiBase}/api/v1/approvals/${id}/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ decision, reason }),
    });
    fetchApprovals();
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Pending Approvals</h1>

      <div className="space-y-4">
        {approvals.map((a) => (
          <div key={a.id} className="bg-white rounded-xl shadow p-5 card-hover">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-mono text-gray-600">Action: {a.action_id}</p>
                <p className="text-xs text-gray-400 mt-1">Requested: {formatDate(a.created_at)}</p>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => handleDecide(a.id, "approved")}
                  className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 transition"
                >
                  ✓ Approve
                </button>
                <button
                  onClick={() => handleDecide(a.id, "rejected")}
                  className="px-4 py-2 bg-red-600 text-white text-sm rounded-lg hover:bg-red-700 transition"
                >
                  ✕ Reject
                </button>
              </div>
            </div>
          </div>
        ))}
        {loading && <div className="text-center text-gray-400">Loading...</div>}
        {!loading && approvals.length === 0 && (
          <div className="text-center text-gray-400 py-8">
            <p className="text-4xl mb-2">✅</p>
            <p>No pending approvals. All caught up!</p>
          </div>
        )}
      </div>
    </div>
  );
}
