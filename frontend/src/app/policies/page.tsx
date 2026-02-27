"use client";

import { useEffect, useState } from "react";
import { formatDate } from "@/lib/utils";

interface Policy {
  id: string;
  name: string;
  description: string | null;
  version: number;
  rules: any;
  is_active: boolean;
  created_at: string;
}

export default function PoliciesPage() {
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", description: "", rules: "" });

  const token = typeof window !== "undefined" ? localStorage.getItem("guardian_token") : null;
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const fetchPolicies = () => {
    if (!token) { setLoading(false); return; }
    fetch(`${apiBase}/api/v1/policies`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.json())
      .then((data) => setPolicies(data.items))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(fetchPolicies, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    try {
      const rulesJson = JSON.parse(form.rules);
      await fetch(`${apiBase}/api/v1/policies`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ name: form.name, description: form.description, rules: rulesJson }),
      });
      setShowCreate(false);
      setForm({ name: "", description: "", rules: "" });
      fetchPolicies();
    } catch (err) {
      alert("Invalid JSON in rules field");
    }
  };

  const toggleActive = async (p: Policy) => {
    if (!token) return;
    await fetch(`${apiBase}/api/v1/policies/${p.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_active: !p.is_active }),
    });
    fetchPolicies();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Policies</h1>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="px-4 py-2 bg-guardian-600 text-white text-sm rounded-lg hover:bg-guardian-700 transition"
        >
          {showCreate ? "Cancel" : "+ New Policy"}
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-white rounded-xl shadow p-6 mb-6 space-y-4">
          <input
            className="w-full border rounded-lg px-3 py-2 text-sm"
            placeholder="Policy name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            required
          />
          <input
            className="w-full border rounded-lg px-3 py-2 text-sm"
            placeholder="Description"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
          <textarea
            className="w-full border rounded-lg px-3 py-2 text-sm font-mono h-40"
            placeholder='{"operator": "AND", "conditions": [...], "action": "block", "risk_boost": 0.3}'
            value={form.rules}
            onChange={(e) => setForm({ ...form, rules: e.target.value })}
            required
          />
          <button type="submit" className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700">
            Create Policy
          </button>
        </form>
      )}

      <div className="space-y-4">
        {policies.map((p) => (
          <div key={p.id} className="bg-white rounded-xl shadow p-5 card-hover">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold">{p.name}</h3>
                  <span className="text-xs text-gray-400">v{p.version}</span>
                  <span
                    className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      p.is_active ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500"
                    }`}
                  >
                    {p.is_active ? "Active" : "Inactive"}
                  </span>
                </div>
                {p.description && <p className="text-sm text-gray-500 mt-1">{p.description}</p>}
                <p className="text-xs text-gray-400 mt-2">{formatDate(p.created_at)}</p>
              </div>
              <button
                onClick={() => toggleActive(p)}
                className={`px-3 py-1 text-xs rounded-lg transition ${
                  p.is_active
                    ? "bg-red-50 text-red-600 hover:bg-red-100"
                    : "bg-green-50 text-green-600 hover:bg-green-100"
                }`}
              >
                {p.is_active ? "Deactivate" : "Activate"}
              </button>
            </div>
            <details className="mt-3">
              <summary className="text-xs text-gray-400 cursor-pointer hover:text-gray-600">Show rules JSON</summary>
              <pre className="mt-2 p-3 bg-gray-50 rounded-lg text-xs overflow-auto max-h-48">
                {JSON.stringify(p.rules, null, 2)}
              </pre>
            </details>
          </div>
        ))}
        {loading && <div className="text-center text-gray-400">Loading...</div>}
        {!loading && policies.length === 0 && (
          <div className="text-center text-gray-400 py-8">No policies defined yet.</div>
        )}
      </div>
    </div>
  );
}
