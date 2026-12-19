"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminCoursesPage() {
  const [courses, setCourses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({
    code: "",
    name: "",
    licence_category: "LMV",
    duration_days: 30,
    total_sessions: 20,
    base_fee: 12000,
    additional_charges: 1500,
    vehicle_category_required: "LMV",
    description: "",
    available_schedules: "Morning (07:00-09:00), Evening (17:00-19:00)",
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch("/courses?include_inactive=true");
      setCourses(res.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load courses");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/courses", { method: "POST", body: JSON.stringify(form) });
      setOpen(false);
      setSuccess("Course added. The AI Registration Assistant now serves this live course.");
      load();
    } catch (err: any) {
      setError(err.message || "Could not create course");
    }
  };

  const toggleActive = async (c: any) => {
    await apiFetch(`/courses/${c.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !c.is_active }),
    });
    load();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#0B1628]">Course Catalogue</h2>
          <p className="text-xs text-slate-500">Single source of truth for student fees and the AI Registration Assistant.</p>
        </div>
        <button type="button" onClick={() => setOpen(true)} className="fg-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> Create Course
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
                  <th>Code</th>
                  <th>Course Name</th>
                  <th>Category</th>
                  <th>Duration</th>
                  <th>Base Fee</th>
                  <th>Total Fee</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {courses.map((c) => (
                  <tr key={c.id}>
                    <td className="font-mono text-xs font-bold">{c.code}</td>
                    <td className="font-bold">{c.name}</td>
                    <td>{c.licence_category}</td>
                    <td>{c.duration_days} days / {c.total_sessions} sessions</td>
                    <td>{formatCurrency(c.base_fee)}</td>
                    <td className="font-bold">{formatCurrency(c.total_fee)}</td>
                    <td><StatusBadge status={c.is_active ? "Active" : "Unavailable"} /></td>
                    <td>
                      <button type="button" onClick={() => toggleActive(c)} className="text-xs font-semibold text-teal-700 hover:underline">
                        {c.is_active ? "Disable" : "Enable"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={open} title="Create Course" onClose={() => setOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input className="fg-input" placeholder="Code (e.g., LMV-PRO)" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} required />
            <input className="fg-input" placeholder="Licence Category" value={form.licence_category} onChange={(e) => setForm({ ...form, licence_category: e.target.value })} required />
          </div>
          <input className="fg-input" placeholder="Course Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <div className="grid grid-cols-2 gap-3">
            <input type="number" className="fg-input" placeholder="Duration (days)" value={form.duration_days} onChange={(e) => setForm({ ...form, duration_days: Number(e.target.value) })} />
            <input type="number" className="fg-input" placeholder="Sessions" value={form.total_sessions} onChange={(e) => setForm({ ...form, total_sessions: Number(e.target.value) })} />
            <input type="number" className="fg-input" placeholder="Base Fee" value={form.base_fee} onChange={(e) => setForm({ ...form, base_fee: Number(e.target.value) })} />
            <input type="number" className="fg-input" placeholder="Additional Charges" value={form.additional_charges} onChange={(e) => setForm({ ...form, additional_charges: Number(e.target.value) })} />
          </div>
          <input className="fg-input" placeholder="Vehicle Category Required" value={form.vehicle_category_required} onChange={(e) => setForm({ ...form, vehicle_category_required: e.target.value })} />
          <textarea className="fg-textarea" placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <button type="submit" className="w-full fg-btn-primary">Save Course</button>
        </form>
      </Modal>
    </div>
  );
}
