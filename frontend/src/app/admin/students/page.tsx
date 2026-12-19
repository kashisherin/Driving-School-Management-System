"use client";

import React, { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminStudentsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [courses, setCourses] = useState<any[]>([]);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [assignTarget, setAssignTarget] = useState<any>(null);
  const [assignInstId, setAssignInstId] = useState("");
  const [assignVehId, setAssignVehId] = useState("");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    course_id: "",
    preferred_time_label: "Morning (07:00-08:00)",
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams();
      if (search) qs.set("search", search);
      if (statusFilter) qs.set("status_filter", statusFilter);
      const [st, c, inst, veh] = await Promise.all([
        apiFetch(`/admin/students?${qs.toString()}`),
        apiFetch("/courses?include_inactive=true"),
        apiFetch("/admin/instructors"),
        apiFetch("/vehicles"),
      ]);
      setStudents(st.items || []);
      setCourses(c.items || []);
      setInstructors(inst.items || []);
      setVehicles(veh.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load students");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [statusFilter]);

  const createStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/admin/students", {
        method: "POST",
        body: JSON.stringify({ ...form, course_id: form.course_id || null }),
      });
      setCreateOpen(false);
      setForm({ full_name: "", email: "", phone: "", course_id: "", preferred_time_label: "Morning (07:00-08:00)" });
      setSuccess("Student account created.");
      load();
    } catch (err: any) {
      setError(err.message || "Failed to create student");
    }
  };

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignTarget) return;
    setError("");
    setSuccess("");
    try {
      if (assignInstId) {
        await apiFetch("/admin/assign-instructor", {
          method: "POST",
          body: JSON.stringify({ student_id: assignTarget.id, instructor_id: assignInstId }),
        });
      }
      if (assignVehId) {
        await apiFetch(`/admin/students/${assignTarget.id}`, {
          method: "PATCH",
          body: JSON.stringify({ assigned_vehicle_id: assignVehId }),
        });
      }
      setAssignTarget(null);
      setSuccess("Allocation updated successfully.");
      load();
    } catch (err: any) {
      setError(err.message || "Allocation failed (check 5-student cap)");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              className="fg-input pl-9 w-64"
              placeholder="Search name, phone, reg ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
            />
          </div>
          <select className="fg-select w-44" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="Approved">Approved</option>
            <option value="Submitted">Submitted</option>
            <option value="Under Review">Under Review</option>
            <option value="Draft">Draft</option>
          </select>
          <button type="button" onClick={load} className="fg-btn-secondary">Filter</button>
        </div>
        <button type="button" onClick={() => setCreateOpen(true)} className="fg-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> Add Student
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
                  <th>Reg ID</th>
                  <th>Student</th>
                  <th>Course</th>
                  <th>Instructor</th>
                  <th>Vehicle</th>
                  <th>Progress</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {students.map((s) => (
                  <tr key={s.id}>
                    <td className="font-mono text-xs font-bold">{s.registration_code}</td>
                    <td>
                      <div className="font-bold text-slate-900">{s.name}</div>
                      <div className="text-[11px] text-slate-500">{s.phone || s.email}</div>
                    </td>
                    <td>{s.course_category || "—"}</td>
                    <td>{s.instructor_name || <span className="text-slate-400">Unassigned</span>}</td>
                    <td>{s.vehicle_name || <span className="text-slate-400">Unassigned</span>}</td>
                    <td>
                      <div className="text-xs font-bold">{s.completion_percentage}%</div>
                      <div className="text-[10px] text-slate-500">{s.classes_completed}/{s.total_classes} lessons</div>
                    </td>
                    <td><StatusBadge status={s.registration_status} /></td>
                    <td>
                      <button
                        type="button"
                        onClick={() => {
                          setAssignTarget(s);
                          setAssignInstId(s.instructor_id || "");
                          setAssignVehId(s.vehicle_id || "");
                        }}
                        className="text-xs font-bold text-teal-700 hover:underline"
                      >
                        Allocate
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={createOpen} title="Add New Student" onClose={() => setCreateOpen(false)}>
        <form onSubmit={createStudent} className="space-y-3">
          <input className="fg-input" placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          <input type="email" className="fg-input" placeholder="Email Address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <input className="fg-input" placeholder="Phone Number" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
          <select className="fg-select" value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })}>
            <option value="">Select course (optional)</option>
            {courses.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.licence_category})</option>)}
          </select>
          <input className="fg-input" placeholder="Preferred slot label" value={form.preferred_time_label} onChange={(e) => setForm({ ...form, preferred_time_label: e.target.value })} />
          <button type="submit" className="w-full fg-btn-primary">Create Student</button>
        </form>
      </Modal>

      <Modal open={!!assignTarget} title={`Allocate Resources · ${assignTarget?.name || ""}`} onClose={() => setAssignTarget(null)}>
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Assign Instructor (max 5 active)</label>
            <select className="fg-select" value={assignInstId} onChange={(e) => setAssignInstId(e.target.value)}>
              <option value="">Keep unchanged</option>
              {instructors.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.name} — {i.capacity_label} ({i.availability_status})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Assign Vehicle</label>
            <select className="fg-select" value={assignVehId} onChange={(e) => setAssignVehId(e.target.value)}>
              <option value="">Keep unchanged</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name} ({v.category}) — {v.status}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" className="w-full fg-btn-primary">Save Allocation</button>
        </form>
      </Modal>
    </div>
  );
}
