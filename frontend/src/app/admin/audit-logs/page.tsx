"use client";

import React, { useEffect, useState } from "react";
import { ScrollText } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { ErrorBanner, LoadingTable } from "@/components/States";

export default function AdminAuditLogsPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch("/admin/audit-logs?limit=150")
      .then((res) => setLogs(res.items || []))
      .catch((e: any) => setError(e.message || "Failed to load audit logs"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-bold text-[#0B1628] flex items-center gap-2">
          <ScrollText className="w-5 h-5 text-teal-700" /> Immutable Audit Logs
        </h2>
        <p className="text-xs text-slate-500">
          Append-only operational trail. Audit records cannot be modified or deleted via the UI or API.
        </p>
      </div>
      {error && <ErrorBanner message={error} />}
      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table fg-table-compact">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Actor</th>
                  <th>Role</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((a) => (
                  <tr key={a.id}>
                    <td className="text-xs text-slate-500 whitespace-nowrap">{formatDateTime(a.created_at)}</td>
                    <td className="font-semibold">{a.actor_name}</td>
                    <td className="font-mono text-[11px]">{a.actor_role}</td>
                    <td className="font-mono text-xs font-bold text-[#0B1628]">{a.action}</td>
                    <td className="text-xs">{a.entity_type}</td>
                    <td className="font-mono text-[11px] text-slate-600 max-w-xs truncate">
                      {a.new_value || a.previous_value || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
