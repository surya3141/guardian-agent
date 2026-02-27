"use client";

import { useEffect, useRef, useState } from "react";
import { formatDate, statusColor, riskColor } from "@/lib/utils";

interface StreamEvent {
  id: string;
  agent_id: string;
  action_type: string;
  description: string | null;
  payload: any;
  timestamp: string;
}

export default function MonitoringPage() {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const esRef = useRef<EventSource | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    const es = new EventSource(`${apiBase}/api/v1/monitoring/stream`);
    esRef.current = es;

    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);
    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        data.timestamp = new Date().toISOString();
        setEvents((prev) => [...prev.slice(-199), data]);
      } catch {}
    };

    return () => es.close();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Live Monitor</h1>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${connected ? "bg-green-500 animate-pulse" : "bg-red-500"}`} />
          <span className="text-sm text-gray-500">{connected ? "Connected" : "Disconnected"}</span>
        </div>
      </div>

      <div className="bg-slate-900 rounded-xl shadow overflow-hidden">
        <div className="p-3 border-b border-slate-700 flex items-center gap-2 text-xs text-slate-400">
          <span>📡</span>
          <span>Redis Stream: guardian:actions</span>
          <span className="ml-auto">{events.length} events</span>
        </div>
        <div className="h-[600px] overflow-auto p-4 font-mono text-xs space-y-2">
          {events.length === 0 && (
            <div className="text-slate-500 text-center py-20">Waiting for agent actions...</div>
          )}
          {events.map((ev, i) => (
            <div key={i} className="flex gap-3 text-slate-300 hover:bg-slate-800 rounded px-2 py-1">
              <span className="text-slate-500 shrink-0">{new Date(ev.timestamp).toLocaleTimeString()}</span>
              <span className="text-cyan-400 shrink-0">[{ev.agent_id}]</span>
              <span className="text-yellow-300">{ev.action_type}</span>
              {ev.description && <span className="text-slate-400 truncate">{ev.description}</span>}
            </div>
          ))}
          <div ref={bottomRef} />
        </div>
      </div>
    </div>
  );
}
