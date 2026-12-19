"use client";

import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { ErrorBanner, LoadingGrid } from "@/components/States";

export default function AdminReportsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch("/admin/dashboard")
      .then(setData)
      .catch((e: any) => setError(e.message || "Failed to load report"))
      .finally(() => setLoading(false));
  }, []);

  const exportCsv = () => {
    if (!data) return;
    const rows = [
      ["Metric", "Value"],
      ...Object.entries(data.kpis).map(([k, v]) => [k, String(v)]),
    ];
    const csv = rows.map((r) => r.map((c) => `"${c}"`).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `firstgear360-report-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingGrid rows={4} />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#0B1628]">Operational & Financial Reports</h2>
          <p className="text-xs text-slate-500">Generated live from PostgreSQL/SQLAlchemy database queries.</p>
        </div>
        <button type="button" onClick={exportCsv} className="fg-btn-primary inline-flex items-center gap-1.5">
          <Download className="w-4 h-4" /> Export CSV Snapshot
        </button>
      </div>

      {data && (
        <div className="fg-panel overflow-hidden">
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Operational Metric</th>
                  <th>Current Live Value</th>
                </tr>
              </thead>
              <tbody>
                <tr><td>Total Enrolled Students</td><td className="font-bold">{data.kpis.total_students}</td></tr>
                <tr><td>Active Students</td><td className="font-bold">{data.kpis.active_students}</td></tr>
                <tr><td>Pending Registrations</td><td className="font-bold">{data.kpis.pending_registrations}</td></tr>
                <tr><td>Active Instructors</td><td className="font-bold">{data.kpis.available_instructors} / {data.kpis.total_instructors}</td></tr>
                <tr><td>Fleet Availability</td><td className="font-bold">{data.kpis.available_vehicles} / {data.kpis.total_vehicles}</td></tr>
                <tr><td>Vehicles Under Maintenance</td><td className="font-bold">{data.kpis.vehicles_under_maintenance}</td></tr>
                <tr><td>Upcoming Driving Tests</td><td className="font-bold">{data.kpis.upcoming_driving_tests}</td></tr>
                <tr><td>Total Revenue Collected</td><td className="font-bold text-emerald-700">{formatCurrency(data.kpis.total_revenue)}</td></tr>
                <tr><td>Outstanding Course Fees</td><td className="font-bold text-rose-700">{formatCurrency(data.kpis.outstanding_fees)}</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
