/** Utility functions. */

import { type ClassValue, clsx } from "clsx";

export function cn(...inputs: string[]) {
  return inputs.filter(Boolean).join(" ");
}

export function formatDate(iso: string) {
  return new Date(iso).toLocaleString();
}

export function riskColor(level: string) {
  switch (level) {
    case "critical": return "text-red-600 bg-red-50";
    case "high": return "text-orange-600 bg-orange-50";
    case "medium": return "text-yellow-600 bg-yellow-50";
    case "low": return "text-green-600 bg-green-50";
    default: return "text-gray-600 bg-gray-50";
  }
}

export function statusColor(status: string) {
  switch (status) {
    case "blocked": return "text-red-700 bg-red-100";
    case "review": return "text-amber-700 bg-amber-100";
    case "rewritten": return "text-blue-700 bg-blue-100";
    case "allowed": return "text-green-700 bg-green-100";
    case "pending": return "text-gray-700 bg-gray-100";
    default: return "text-gray-600 bg-gray-50";
  }
}
