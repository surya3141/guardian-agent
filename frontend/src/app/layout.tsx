import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Guardian Agent — AI Risk Monitoring",
  description: "Real-time AI agent risk monitoring, policy enforcement, and compliance system.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen flex">
          {/* Sidebar */}
          <aside className="w-64 bg-slate-900 text-white flex flex-col">
            <div className="p-6 border-b border-slate-700">
              <h1 className="text-xl font-bold tracking-tight">🛡️ Guardian Agent</h1>
              <p className="text-xs text-slate-400 mt-1">AI Risk Monitoring</p>
            </div>
            <nav className="flex-1 p-4 space-y-1">
              <NavLink href="/" label="Dashboard" icon="📊" />
              <NavLink href="/actions" label="Agent Actions" icon="⚡" />
              <NavLink href="/policies" label="Policies" icon="📋" />
              <NavLink href="/approvals" label="Approvals" icon="✅" />
              <NavLink href="/monitoring" label="Live Monitor" icon="📡" />
            </nav>
            <div className="p-4 border-t border-slate-700 text-xs text-slate-500">
              v0.1.0 · Guardian Agent
            </div>
          </aside>

          {/* Main content */}
          <main className="flex-1 overflow-auto">
            <div className="p-8">{children}</div>
          </main>
        </div>
      </body>
    </html>
  );
}

function NavLink({ href, label, icon }: { href: string; label: string; icon: string }) {
  return (
    <a
      href={href}
      className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
    >
      <span>{icon}</span>
      <span>{label}</span>
    </a>
  );
}
