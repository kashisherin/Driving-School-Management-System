"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminTestsPage() {
  const [tests, setTests] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({
    student_id: "",
    instructor_id: "",
    vehicle_id: "",
    test_date: new Date(Date.now() + 86400000 * 14).toISOString().slice(0, 10),
    test_centre: "Ernakulam RTO Ground, Kakkanad",
    test_category: "LMV",
    status: "Scheduled",
    result: "",
  });

  const load = async () => {
    setLoading(true);
    try {
      const [t, s, i, v] = await Promise.all([
        apiFetch("/admin/tests"),
        apiFetch("/admin/students"),
        apiFetch("/admin/instructors"),
        apiFetch("/vehicles"),
      ]);
      setTests(t.items || []);
      setStudents(s.items || []);
      setInstructors(i.items || []);
      setVehicles(v.items || []);
      if (s.items?.length && !form.student_id) {
        setForm((p) => ({ ...p, student_id: s.items[0].id }));
      }
    } catch (e: any) {
      setError(e.message || "Failed to load driving tests");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/admin/tests", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          instructor_id: form.instructor_id || null,
          vehicle_id: form.vehicle_id || null,
          result: form.result || null,
        }),
      });
      setOpen(false);
      setSuccess("Driving test allocated and student notified.");
      load();
    } catch (err: any) {
      setError(err.message || "Failed to save test allocation");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#0B1628]">Driving Test Allocation</h2>
          <p className="text-xs text-slate-500">Schedule RTO tests, assign vehicles, and automatically compute student countdowns.</p>
        </div>
        <button type="button" onClick={() => setOpen(true)} className="fg-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> Allocate Test
        </button>
      </div>
      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Category</th>
                  <th>Test Date</th>
                  <th>Countdown</th>
                  <th>Centre</th>
                  <th>Vehicle</th>
                  <th>Status</th>
                  <th>Result</th>
                </tr>
              </thead>
              <tbody>
                {tests.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <div className="font-bold">{t.student_name}</div>
                      <div className="text-[11px] font-mono text-slate-500">{t.registration_code}</div>
                    </td>
                    <td>{t.test_category}</td>
                    <td>{formatDate(t.test_date)}</td>
                    <td className="font-bold text-teal-700">
                      {t.days_remaining !== null ? `${t.days_remaining}d` : "—"}
                    </td>
                    <td>{t.test_centre || "—"}</td>
                    <td>{t.vehicle_name || "—"}</td>
                    <td><StatusBadge status={t.status} /></td>
                    <td>{t.result || "Pending"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={open} title="Allocate / Update Driving Test" onClose={() => setOpen(false)}>
        <form onSubmit={save} className="space-y-3">
          <select className="fg-select" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })}>
            {students.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.registration_code})</option>)}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <input type="date" className="fg-input" value={form.test_date} onChange={(e) => setForm({ ...form, test_date: e.target.value })} />
            <input className="fg-input" placeholder="Category (LMV)" value={form.test_category} onChange={(e) => setForm({ ...form, test_category: e.target.value })} />
          </div>
          <input className="fg-input" placeholder="Test Centre" value={form.test_centre} onChange={(e) => setForm({ ...form, test_centre: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <select className="fg-select" value={form.instructor_id} onChange={(e) => setForm({ ...form, instructor_id: e.target.value })}>
              <option value="">Instructor...</option>
              {instructors.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
            </select>
            <select className="fg-select" value={form.vehicle_id} onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })}>
              <option value="">Vehicle...</option>
              {vehicles.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select className="fg-select" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option>Not Allocated</option><option>Scheduled</option><option>Completed</option>
              <option>Passed</option><option>Failed</option><option>Rescheduled</option>
            </select>
            <input className="fg-input" placeholder="Result (optional)" value={form.result} onChange={(e) => setForm({ ...form, result: e.target.value })} />
          </div>
          <button type="submit" className="w-full fg-btn-primary">Save Test Allocation</button>
        </form>
      </Modal>
    </div>
  );
}
