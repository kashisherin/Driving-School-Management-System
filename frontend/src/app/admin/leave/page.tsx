"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

export default function AdminLeavesPage() {
  const [studentLeaves, setStudentLeaves] = useState<any[]>([]);
  const [instructorLeaves, setInstructorLeaves] = useState<any[]>([]);
  const [replacementMap, setReplacementMap] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const res = await apiFetch("/admin/leaves");
      setStudentLeaves(res.student_leaves || []);
      setInstructorLeaves(res.instructor_leaves || []);
    } catch (e: any) {
      setError(e.message || "Failed to load leaves");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const reviewStudentLeave = async (id: string, decision: "Approved" | "Rejected") => {
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch(`/admin/student-leaves/${id}/review`, {
        method: "PATCH",
        body: JSON.stringify({ decision }),
      });
      setSuccess(
        decision === "Approved"
          ? `Student leave approved. Slot released & ${res.eligible_students_notified} eligible student(s) notified.`
          : "Student leave rejected."
      );
      load();
    } catch (e: any) {
      setError(e.message || "Could not review leave");
    }
  };

  const reviewInstructorLeave = async (id: string, decision: "Approved" | "Rejected") => {
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch(`/admin/instructor-leaves/${id}/review`, {
        method: "PATCH",
        body: JSON.stringify({
          decision,
          replacement_instructor_id: replacementMap[id] || null,
        }),
      });
      setSuccess(
        decision === "Approved"
          ? `Instructor leave approved. ${res.reassigned_students} student(s) & ${res.reassigned_sessions} session(s) reassigned.`
          : "Instructor leave rejected."
      );
      load();
    } catch (e: any) {
      setError(e.message || "Reassignment conflict");
    }
  };

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-[#0B1628]">Student Leave Requests (Auto Slot Release)</h3>
        </div>
        {studentLeaves.length === 0 ? (
          <div className="p-5"><EmptyState title="No student leave requests" description="Pending and processed requests appear here." /></div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Date & Time</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {studentLeaves.map((lv) => (
                  <tr key={lv.id}>
                    <td>
                      <div className="font-bold">{lv.student_name}</div>
                      <div className="text-[11px] font-mono text-slate-500">{lv.registration_code}</div>
                    </td>
                    <td>{formatDate(lv.leave_date)} · {lv.session_time}</td>
                    <td>{lv.reason}</td>
                    <td><StatusBadge status={lv.status} /></td>
                    <td>
                      {lv.status === "Pending" ? (
                        <div className="flex gap-2">
                          <button type="button" onClick={() => reviewStudentLeave(lv.id, "Approved")} className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-semibold">
                            Approve & Release
                          </button>
                          <button type="button" onClick={() => reviewStudentLeave(lv.id, "Rejected")} className="px-2.5 py-1 rounded bg-rose-100 text-rose-700 text-xs font-semibold">
                            Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Reviewed</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-[#0B1628]">Instructor Leave Requests (Replacement Cover)</h3>
        </div>
        {instructorLeaves.length === 0 ? (
          <div className="p-5"><EmptyState title="No instructor leave requests" description="Cover suggestions respect the 5-student active cap." /></div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Instructor</th>
                  <th>Dates</th>
                  <th>Affected</th>
                  <th>Replacement</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {instructorLeaves.map((lv) => (
                  <tr key={lv.id}>
                    <td className="font-bold">{lv.instructor_name}</td>
                    <td>{formatDate(lv.start_date)} – {formatDate(lv.end_date)}</td>
                    <td>{lv.affected_student_count} student(s)</td>
                    <td>
                      {lv.status === "Pending" && lv.suggestions?.length > 0 ? (
                        <select
                          className="fg-select text-xs py-1"
                          value={replacementMap[lv.id] ?? lv.suggested_replacement_id ?? ""}
                          onChange={(e) => setReplacementMap((p) => ({ ...p, [lv.id]: e.target.value }))}
                        >
                          <option value="">Select cover...</option>
                          {lv.suggestions.map((s: any) => (
                            <option key={s.instructor_id} value={s.instructor_id}>
                              {s.name} ({s.current_students}/{s.max_students} used)
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="text-xs">{lv.suggested_replacement_name || lv.conflict_note || "—"}</span>
                      )}
                    </td>
                    <td><StatusBadge status={lv.status} /></td>
                    <td>
                      {lv.status === "Pending" ? (
                        <div className="flex gap-2">
                          <button type="button" onClick={() => reviewInstructorLeave(lv.id, "Approved")} className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-semibold">
                            Approve
                          </button>
                          <button type="button" onClick={() => reviewInstructorLeave(lv.id, "Rejected")} className="px-2.5 py-1 rounded bg-rose-100 text-rose-700 text-xs font-semibold">
                            Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Reviewed</span>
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
