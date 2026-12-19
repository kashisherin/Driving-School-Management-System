"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function InstructorSchedulePage() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch("/instructors/me/schedule");
      setSessions(res.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load timetable");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markSession = async (id: string, status: string, attendance: string) => {
    setError("");
    setSuccess("");
    try {
      await apiFetch(`/instructors/me/sessions/${id}/complete`, {
        method: "PATCH",
        body: JSON.stringify({ status, attendance_status: attendance }),
      });
      setSuccess(`Session marked ${status} (${attendance}). Student progress updated.`);
      load();
    } catch (e: any) {
      setError(e.message || "Failed to update session");
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-bold text-[#1C2331]">Daily & Upcoming Timetable</h2>
        <p className="text-xs text-slate-500">Mark attendance and driving session completion directly.</p>
      </div>
      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : sessions.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No sessions scheduled" description="Your assigned lessons will populate here." />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table fg-table-compact">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Time</th>
                  <th>Student</th>
                  <th>Lesson</th>
                  <th>Topic</th>
                  <th>Vehicle</th>
                  <th>Status</th>
                  <th>Attendance Action</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.id}>
                    <td className="font-semibold">{formatDate(s.session_date)}</td>
                    <td className="font-mono">{s.start_time}–{s.end_time}</td>
                    <td className="font-bold">{s.student_name}</td>
                    <td>#{s.lesson_number}</td>
                    <td>{s.topic}</td>
                    <td>{s.vehicle_name || "—"}</td>
                    <td><StatusBadge status={s.status} /></td>
                    <td>
                      {s.status === "Scheduled" ? (
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => markSession(s.id, "Completed", "Present")}
                            className="px-2 py-1 rounded bg-emerald-600 text-white text-[11px] font-semibold hover:bg-emerald-700"
                          >
                            Complete
                          </button>
                          <button
                            type="button"
                            onClick={() => markSession(s.id, "No Show", "Absent")}
                            className="px-2 py-1 rounded bg-slate-200 text-slate-800 text-[11px] font-semibold hover:bg-slate-300"
                          >
                            Absent
                          </button>
                        </div>
                      ) : (
                        <span className="text-[11px] text-slate-400">Recorded</span>
                      )}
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
