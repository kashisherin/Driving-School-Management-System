"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { EmptyState, ErrorBanner, LoadingTable } from "@/components/States";

export default function InstructorStudentsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [capacity, setCapacity] = useState<{ active: number; max: number; label: string } | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch("/instructors/me/students");
      setStudents(res.items || []);
      setCapacity(res.capacity);
    } catch (e: any) {
      setError(e.message || "Failed to load assigned students");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openDetail = async (studentId: string) => {
    try {
      const res = await apiFetch(`/instructors/me/students/${studentId}`);
      setSelectedDetail(res);
    } catch (e: any) {
      setError(e.message || "Could not load student record");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-[#1C2331]">Assigned Students</h2>
          <p className="text-xs text-slate-500">Maximum 5 active students enforced under normal allocation policy.</p>
        </div>
        {capacity && (
          <div className="flex items-center gap-3">
            <div className="fg-seats-row" aria-label={`Capacity ${capacity.label}`}>
              {Array.from({ length: capacity.max || 5 }).map((_, idx) => {
                const occupied = idx < capacity.active;
                const isFull = capacity.active >= (capacity.max || 5);
                return (
                  <span
                    key={idx}
                    className={`fg-seat-slot ${
                      occupied
                        ? isFull
                          ? "fg-seat-slot-filled fg-seat-slot-filled-full"
                          : "fg-seat-slot-filled"
                        : ""
                    }`}
                  >
                    {occupied ? `S${idx + 1}` : "+"}
                  </span>
                );
              })}
            </div>
            <span className="text-xs font-extrabold text-[#17191A]">{capacity.label} Active</span>
          </div>
        )}
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : students.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No students assigned" description="Assigned learners will appear in this compact roster." />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table fg-table-compact">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Phone</th>
                  <th>Reg ID</th>
                  <th>Course</th>
                  <th>Time</th>
                  <th>Vehicle</th>
                  <th>Done</th>
                  <th>Left</th>
                  <th>Score</th>
                  <th>Test Date</th>
                  <th>Readiness</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {students.map((s) => (
                  <tr key={s.id}>
                    <td className="font-bold text-[#1C2331]">{s.name}</td>
                    <td>{s.phone || "—"}</td>
                    <td className="font-mono text-[11px]">{s.registration_id}</td>
                    <td>{s.course_category || "—"}</td>
                    <td>{s.training_time || "—"}</td>
                    <td>{s.vehicle_name || "—"}</td>
                    <td className="font-bold">{s.completed_lessons}</td>
                    <td>{s.remaining_lessons}</td>
                    <td className="font-bold text-blue-700">
                      {s.overall_score !== null ? `${s.overall_score}/10` : "—"}
                    </td>
                    <td>{s.test_date ? formatDate(s.test_date) : "Pending"}</td>
                    <td><StatusBadge status={s.test_readiness} /></td>
                    <td>
                      <button
                        type="button"
                        onClick={() => openDetail(s.id)}
                        className="text-xs font-bold text-blue-600 hover:underline"
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal
        open={!!selectedDetail}
        title={selectedDetail ? `Student Profile · ${selectedDetail.student.name}` : ""}
        onClose={() => setSelectedDetail(null)}
        maxWidth="max-w-2xl"
      >
        {selectedDetail && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3 bg-slate-50 p-3 rounded-lg border border-slate-200">
              <div><span className="text-slate-500 block">Reg ID</span><strong className="font-mono">{selectedDetail.student.registration_code}</strong></div>
              <div><span className="text-slate-500 block">Phone</span><strong>{selectedDetail.student.phone || "—"}</strong></div>
              <div><span className="text-slate-500 block">Course</span><strong>{selectedDetail.student.course_name || "—"}</strong></div>
              <div><span className="text-slate-500 block">Lessons</span><strong>{selectedDetail.progress.classes_completed}/{selectedDetail.progress.total_classes}</strong></div>
              <div><span className="text-slate-500 block">Average Score</span><strong>{selectedDetail.progress.overall_average ?? "—"}</strong></div>
              <div><span className="text-slate-500 block">Test Date</span><strong>{selectedDetail.test_date ? formatDate(selectedDetail.test_date) : "Pending"}</strong></div>
            </div>
            <div>
              <h4 className="font-bold text-slate-900 mb-2">Recent Evaluations</h4>
              {selectedDetail.evaluations.length === 0 ? (
                <p className="text-slate-500">No evaluations submitted yet.</p>
              ) : (
                <div className="space-y-2">
                  {selectedDetail.evaluations.map((e: any) => (
                    <div key={e.id} className="p-2.5 border border-slate-200 rounded bg-white">
                      <div className="flex justify-between font-semibold">
                        <span>{formatDate(e.lesson_date)}</span>
                        <span className="text-blue-700">{e.overall_score}/10</span>
                      </div>
                      <p className="text-slate-600 mt-1">{e.comments || e.recommended_improvement || "—"}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="pt-2 flex justify-end">
              <Link href={`/instructor/evaluations?student=${selectedDetail.student.id}`} className="fg-btn-primary">
                Add Evaluation
              </Link>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
