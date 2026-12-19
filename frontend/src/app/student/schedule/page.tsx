"use client";

import React, { useEffect, useState } from "react";
import { CalendarClock, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingTable } from "@/components/States";

export default function StudentSchedulePage() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [aiTip, setAiTip] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await apiFetch("/students/me/schedule");
      setSessions(data.items || []);
    } catch (e: any) {
      setError(e.message || "Could not load schedule");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const askSchedulingAssistant = async () => {
    try {
      const res = await apiFetch("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: "Summarize my upcoming schedule and open slots",
          agent_type: "scheduling",
        }),
      });
      setAiTip(res);
    } catch (e: any) {
      setError(e.message || "Scheduling assistant unavailable");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-[#0F223D] flex items-center gap-2">
            <CalendarClock className="w-5 h-5 text-teal-700" /> My Driving Schedule
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            All upcoming and completed practical training lessons assigned to you.
          </p>
        </div>
        <button
          type="button"
          onClick={askSchedulingAssistant}
          className="fg-btn-secondary inline-flex items-center gap-1.5"
        >
          <Sparkles className="w-4 h-4 text-teal-700" /> AI Schedule Summary
        </button>
      </div>

      {aiTip && (
        <div className="fg-panel p-4 bg-[#0F223D] text-white border-0 text-sm">
          <div className="text-[11px] uppercase tracking-wider text-teal-300 font-bold mb-1">
            Verified Schedule Assistant ({aiTip.provider})
          </div>
          {aiTip.reply}
        </div>
      )}

      {error && <ErrorBanner message={error} onRetry={load} />}
      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : sessions.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="No sessions scheduled yet"
              description="Once your course registration is approved and allocated, your timetable appears here."
            />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Lesson</th>
                  <th>Date</th>
                  <th>Time</th>
                  <th>Topic</th>
                  <th>Instructor</th>
                  <th>Vehicle</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.id}>
                    <td className="font-mono font-bold">#{s.lesson_number}</td>
                    <td className="font-semibold">{formatDate(s.session_date)}</td>
                    <td>{s.start_time} – {s.end_time}</td>
                    <td>{s.topic || "Practical Training"}</td>
                    <td>{s.instructor_name || "Pending"}</td>
                    <td>
                      <div>{s.vehicle_name || "Pending"}</div>
                      {s.vehicle_registration && (
                        <div className="text-[11px] font-mono text-slate-400">{s.vehicle_registration}</div>
                      )}
                    </td>
                    <td><StatusBadge status={s.status} /></td>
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
