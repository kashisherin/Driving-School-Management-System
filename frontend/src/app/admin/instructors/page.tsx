"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminInstructorsPage() {
  const [items, setItems] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    licence_number: "",
    experience_years: 4,
    specializations: "LMV, Defensive Driving",
    assigned_vehicle_id: "",
    is_accessibility_certified: false,
  });

  const load = async () => {
    setLoading(true);
    try {
      const [inst, veh] = await Promise.all([apiFetch("/admin/instructors"), apiFetch("/vehicles")]);
      setItems(inst.items || []);
      setVehicles(veh.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load instructors");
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
      await apiFetch("/admin/instructors", {
        method: "POST",
        body: JSON.stringify({ ...form, assigned_vehicle_id: form.assigned_vehicle_id || null }),
      });
      setOpen(false);
      setSuccess("Instructor added.");
      load();
    } catch (err: any) {
      setError(err.message || "Could not add instructor");
    }
  };

  const toggleActive = async (inst: any) => {
    await apiFetch(`/admin/instructors/${inst.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !inst.is_active }),
    });
    load();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#0B1628]">Instructor Management</h2>
          <p className="text-xs text-slate-500">Strict 5-student active allocation ratio enforced across assignments.</p>
        </div>
        <button type="button" onClick={() => setOpen(true)} className="fg-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> Add Instructor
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
                  <th>Instructor</th>
                  <th>Specializations</th>
                  <th>Vehicle</th>
                  <th>Capacity</th>
                  <th>Avg Score</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {items.map((i) => (
                  <tr key={i.id}>
                    <td className="font-mono text-xs font-bold">{i.instructor_code}</td>
                    <td>
                      <div className="font-bold">{i.name}</div>
                      <div className="text-[11px] text-slate-500">{i.phone || i.email}</div>
                    </td>
                    <td className="text-xs">{i.specializations}</td>
                    <td>{i.assigned_vehicle_name || "Unassigned"}</td>
                    <td>
                      <span className="font-bold">{i.capacity_label}</span>
                      <div className="w-20 h-1.5 bg-slate-200 rounded mt-1 overflow-hidden">
                        <div
                          className={`h-full ${i.active_students >= 5 ? "bg-rose-600" : "bg-blue-600"}`}
                          style={{ width: `${Math.min(100, (i.active_students / i.max_students) * 100)}%` }}
                        />
                      </div>
                    </td>
                    <td>{i.avg_score_given !== null ? `${i.avg_score_given}/10` : "—"}</td>
                    <td><StatusBadge status={i.is_active ? i.availability_status : "Unavailable"} /></td>
                    <td>
                      <button type="button" onClick={() => toggleActive(i)} className="text-xs font-semibold text-slate-700 hover:underline">
                        {i.is_active ? "Deactivate" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={open} title="Add Instructor" onClose={() => setOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <input className="fg-input" placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          <input type="email" className="fg-input" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <input className="fg-input" placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
          <input className="fg-input" placeholder="Instructor Licence Number" value={form.licence_number} onChange={(e) => setForm({ ...form, licence_number: e.target.value })} required />
          <input className="fg-input" placeholder="Specializations" value={form.specializations} onChange={(e) => setForm({ ...form, specializations: e.target.value })} />
          <select className="fg-select" value={form.assigned_vehicle_id} onChange={(e) => setForm({ ...form, assigned_vehicle_id: e.target.value })}>
            <option value="">Assign vehicle (optional)</option>
            {vehicles.map((v) => <option key={v.id} value={v.id}>{v.name} ({v.registration_number})</option>)}
          </select>
          <label className="flex items-center gap-2 text-xs text-slate-700">
            <input type="checkbox" checked={form.is_accessibility_certified} onChange={(e) => setForm({ ...form, is_accessibility_certified: e.target.checked })} />
            Accessibility / Special Care Certified
          </label>
          <button type="submit" className="w-full fg-btn-primary">Create Instructor</button>
        </form>
      </Modal>
    </div>
  );
}
