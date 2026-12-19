"use client";

import React, { useEffect, useState } from "react";
import { CalendarClock } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminSchedulingPage() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [conflictDetails, setConflictDetails] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({
    student_id: "",
    instructor_id: "",
    vehicle_id: "",
    session_date: new Date(Date.now() + 86400000 * 2).toISOString().slice(0, 10),
    start_time: "09:00",
    end_time: "10:00",
    topic: "Practical Driving Lesson",
  });

  const load = async () => {
    setLoading(true);
    try {
      const [sess, st, inst, veh] = await Promise.all([
        apiFetch("/admin/sessions"),
        apiFetch("/admin/students"),
        apiFetch("/admin/instructors"),
        apiFetch("/vehicles"),
      ]);
      setSessions(sess.items || []);
      setStudents(st.items || []);
      setInstructors(inst.items || []);
      setVehicles(veh.items || []);
      if (st.items?.length && !form.student_id) {
        setForm((p) => ({
          ...p,
          student_id: st.items[0].id,
          instructor_id: inst.items?.[0]?.id || "",
          vehicle_id: veh.items?.[0]?.id || "",
        }));
      }
    } catch (e: any) {
      setError(e.message || "Failed to load scheduling engine");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const schedule = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setConflictDetails([]);
    try {
      const res = await apiFetch("/admin/sessions", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          vehicle_id: form.vehicle_id || null,
          start_time: `${form.start_time}:00`,
          end_time: `${form.end_time}:00`,
        }),
      });
      setSuccess(`Session #${res.lesson_number} scheduled with zero conflicts.`);
      load();
    } catch (err: any) {
      setError(err.message || "Scheduling conflict detected");
      if (err?.data?.detail?.conflicts) {
        setConflictDetails(err.data.detail.conflicts);
      }
    }
  };

  return (
    <div className="space-y-5">
      {error && <ErrorBanner message={error} />}
      {conflictDetails.length > 0 && (
        <div className="p-4 rounded-lg border border-amber-300 bg-amber-50 text-xs text-amber-900 space-y-1">
          <div className="font-bold">Conflict Detection Report:</div>
          <ul className="list-disc pl-5">
            {conflictDetails.map((c, idx) => <li key={idx}>{c}</li>)}
          </ul>
        </div>
      )}
      {success && <SuccessBanner message={success} />}

      <form onSubmit={schedule} className="fg-panel p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#0B1628]">
          <CalendarClock className="w-4 h-4 text-teal-700" /> Schedule Driving Session (Conflict Checked)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <select className="fg-select" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })}>
            {students.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select className="fg-select" value={form.instructor_id} onChange={(e) => setForm({ ...form, instructor_id: e.target.value })}>
            {instructors.map((i) => <option key={i.id} value={i.id}>{i.name} ({i.capacity_label})</option>)}
          </select>
          <select className="fg-select" value={form.vehicle_id} onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })}>
            <option value="">No vehicle</option>
            {vehicles.map((v) => <option key={v.id} value={v.id}>{v.name} ({v.category})</option>)}
          </select>
          <input type="date" className="fg-input" value={form.session_date} onChange={(e) => setForm({ ...form, session_date: e.target.value })} />
          <input type="time" className="fg-input" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
          <input type="time" className="fg-input" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
        </div>
        <div className="flex flex-wrap gap-3">
          <input className="fg-input flex-1" value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} placeholder="Session topic" />
          <button type="submit" className="fg-btn-primary">Verify & Schedule</button>
        </div>
      </form>

      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Time</th>
                  <th>Student</th>
                  <th>Instructor</th>
                  <th>Vehicle</th>
                  <th>Topic</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.id}>
                    <td className="font-semibold">{formatDate(s.session_date)}</td>
                    <td className="font-mono text-xs">{s.start_time}–{s.end_time}</td>
                    <td>{s.student_name}</td>
                    <td>{s.instructor_name}</td>
                    <td>{s.vehicle_name || "—"}</td>
                    <td>{s.topic}</td>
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
