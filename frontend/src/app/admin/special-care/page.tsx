"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

export default function AdminSpecialCarePage() {
  const [requests, setRequests] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [target, setTarget] = useState<any>(null);
  const [status, setStatus] = useState("Approved");
  const [cost, setCost] = useState("0");
  const [vehId, setVehId] = useState("");
  const [instId, setInstId] = useState("");
  const [remarks, setRemarks] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const [r, v, i] = await Promise.all([
        apiFetch("/special-care/admin/all"),
        apiFetch("/vehicles"),
        apiFetch("/admin/instructors"),
      ]);
      setRequests(r.items || []);
      setVehicles(v.items || []);
      setInstructors(i.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load special care requests");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target) return;
    try {
      await apiFetch(`/special-care/${target.id}/review`, {
        method: "PATCH",
        body: JSON.stringify({
          status,
          additional_cost: Number(cost),
          assigned_vehicle_id: vehId || null,
          assigned_instructor_id: instId || null,
          admin_remarks: remarks,
        }),
      });
      setTarget(null);
      setSuccess("Accessibility request updated and student notified.");
      load();
    } catch (err: any) {
      setError(err.message || "Review update failed");
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-bold text-[#0B1628]">Special Care & Accessibility Management</h2>
        <p className="text-xs text-slate-500">Assess compatibility, allocate adapted vehicles & certified instructors, and manage additional fees.</p>
      </div>
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel overflow-hidden">
        {requests.length === 0 ? (
          <div className="p-5"><EmptyState title="No accessibility requests" description="Student special care submissions appear here." /></div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Category</th>
                  <th>Equipment</th>
                  <th>Add. Fee</th>
                  <th>Vehicle</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {requests.map((r) => (
                  <tr key={r.id}>
                    <td className="font-bold">{r.student_name}</td>
                    <td>{r.request_category}</td>
                    <td>{r.required_equipment || "—"}</td>
                    <td>{formatCurrency(r.additional_cost)}</td>
                    <td>{r.assigned_vehicle_name || "Unassigned"}</td>
                    <td><StatusBadge status={r.status} /></td>
                    <td>
                      <button
                        type="button"
                        onClick={() => {
                          setTarget(r);
                          setStatus(r.status === "Submitted" ? "Approved" : r.status);
                          setCost(String(r.additional_cost || 0));
                          setVehId(r.assigned_vehicle_id || "");
                          setInstId(r.assigned_instructor_id || "");
                        }}
                        className="text-xs font-bold text-teal-700 hover:underline"
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={!!target} title={`Assess Request · ${target?.student_name || ""}`} onClose={() => setTarget(null)}>
        <form onSubmit={submitReview} className="space-y-3">
          <select className="fg-select" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option>Under Review</option>
            <option>More Information Required</option>
            <option>Approved</option>
            <option>Rejected</option>
            <option>Completed</option>
          </select>
          <input type="number" className="fg-input" placeholder="Additional Cost (INR)" value={cost} onChange={(e) => setCost(e.target.value)} />
          <select className="fg-select" value={vehId} onChange={(e) => setVehId(e.target.value)}>
            <option value="">Assign compatible vehicle...</option>
            {vehicles.map((v) => (
              <option key={v.id} value={v.id}>{v.name}{v.is_accessible ? " (Accessible)" : ""}</option>
            ))}
          </select>
          <select className="fg-select" value={instId} onChange={(e) => setInstId(e.target.value)}>
            <option value="">Assign specialist instructor...</option>
            {instructors.map((i) => (
              <option key={i.id} value={i.id}>{i.name}{i.is_accessibility_certified ? " (Certified)" : ""}</option>
            ))}
          </select>
          <textarea className="fg-textarea" placeholder="Assessment remarks..." value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          <button type="submit" className="w-full fg-btn-primary">Save Assessment</button>
        </form>
      </Modal>
    </div>
  );
}
