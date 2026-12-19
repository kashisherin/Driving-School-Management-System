import React from "react";

const VARIANT_MAP: Record<string, string> = {
  approved: "fg-badge-success",
  active: "fg-badge-success",
  available: "fg-badge-success",
  paid: "fg-badge-success",
  completed: "fg-badge-success",
  passed: "fg-badge-success",
  confirmed: "fg-badge-success",
  present: "fg-badge-success",
  "test ready": "fg-badge-success",
  pending: "fg-badge-warning",
  "under review": "fg-badge-warning",
  submitted: "fg-badge-info",
  scheduled: "fg-badge-info",
  "in use": "fg-badge-info",
  "in progress": "fg-badge-info",
  partial: "fg-badge-warning",
  "documents required": "fg-badge-warning",
  "more information required": "fg-badge-warning",
  "nearly ready": "fg-badge-info",
  "on leave": "fg-badge-warning",
  maintenance: "fg-badge-warning",
  rescheduled: "fg-badge-warning",
  rejected: "fg-badge-danger",
  failed: "fg-badge-danger",
  unpaid: "fg-badge-danger",
  unavailable: "fg-badge-danger",
  expired: "fg-badge-danger",
  critical: "fg-badge-danger",
  high: "fg-badge-danger",
  absent: "fg-badge-danger",
  cancelled: "fg-badge-neutral",
  draft: "fg-badge-neutral",
  "not allocated": "fg-badge-neutral",
  "needs more practice": "fg-badge-warning",
};

export function StatusBadge({ status }: { status?: string | null }) {
  const label = status || "Pending";
  const cls = VARIANT_MAP[label.toLowerCase()] || "fg-badge-neutral";
  return <span className={`fg-badge ${cls}`}>{label}</span>;
}
