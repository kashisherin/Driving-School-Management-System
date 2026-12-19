"use client";

import React, { useEffect, useState } from "react";
import { CalendarOff } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

export default function InstructorLeavePage() {
  const [leaves, setLeaves] = useState<any[]>([]);
  const [startDate, setStartDate] = useState(new Date(Date.now() + 86400000 * 3).toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState(new Date(Date.now() + 86400000 * 4).toISOString().slice(0, 10));
  const [reason, setReason] = useState("");
  const [previewResult, setPreviewResult] = useState<any>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const res = await apiFetch("/instructor-leaves/me");
      setLeaves(res.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load leaves");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch("/instructor-leaves", {
        method: "POST",
        body: JSON.stringify({ start_date: startDate, end_date: endDate, reason }),
      });
      setPreviewResult(res);
      setReason("");
      setSuccess(
        `Leave submitted. ${res.affected_student_count} student(s) identified for replacement scheduling.`
      );
      load();
    } catch (err: any) {
      setError(err.message || "Failed to submit leave request");
    }
  };

  return (
    <div className="space-y-5">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <form onSubmit={submit} className="lg:col-span-5 fg-panel p-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#1C2331]">
            <CalendarOff className="w-4 h-4 text-blue-600" /> Apply for Instructor Leave
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Start Date</label>
              <input type="date" className="fg-input" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">End Date</label>
              <input type="date" className="fg-input" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Reason</label>
            <textarea className="fg-textarea min-h-[90px]" value={reason} onChange={(e) => setReason(e.target.value)} required />
          </div>
          <button type="submit" className="w-full fg-btn-primary">
            Submit Leave Request
          </button>
          <p className="text-[11px] text-slate-500">
            The system automatically checks replacement instructors while preserving the 5-student
            active allocation limit. No student class is silently dropped.
          </p>
        </form>

        <div className="lg:col-span-7 fg-panel p-5">
          <h3 className="text-sm font-bold text-[#1C2331] mb-3">My Leave History</h3>
          {previewResult?.conflict_note && (
            <div className="mb-3 p-3 rounded bg-amber-50 border border-amber-200 text-xs text-amber-900">
              {previewResult.conflict_note}
            </div>
          )}
          {leaves.length === 0 ? (
            <EmptyState title="No leave requests" description="Applied leave dates and cover status appear here." />
          ) : (
            <div className="fg-table-wrap">
              <table className="fg-table fg-table-compact">
                <thead>
                  <tr>
                    <th>Dates</th>
                    <th>Affected Students</th>
                    <th>Reason</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {leaves.map((lv) => (
                    <tr key={lv.id}>
                      <td className="font-semibold">
                        {formatDate(lv.start_date)} – {formatDate(lv.end_date)}
                      </td>
                      <td>{lv.affected_student_count}</td>
                      <td>{lv.reason}</td>
                      <td><StatusBadge status={lv.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
