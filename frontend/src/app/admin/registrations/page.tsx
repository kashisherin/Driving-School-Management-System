"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { EmptyState, ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminRegistrationsPage() {
  const [regs, setRegs] = useState<any[]>([]);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [target, setTarget] = useState<any>(null);
  const [action, setAction] = useState("Approve");
  const [instructorId, setInstructorId] = useState("");
  const [vehicleId, setVehicleId] = useState("");
  const [reason, setReason] = useState("");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [r, i, v] = await Promise.all([
        apiFetch("/admin/registrations"),
        apiFetch("/admin/instructors"),
        apiFetch("/vehicles"),
      ]);
      setRegs(r.items || []);
      setInstructors(i.items || []);
      setVehicles(v.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load registrations");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target) return;
    setError("");
    setSuccess("");
    try {
      await apiFetch(`/registrations/${target.id}/review`, {
        method: "PATCH",
        body: JSON.stringify({
          action,
          rejection_reason: reason || null,
          admin_notes: notes || null,
          instructor_id: instructorId || null,
          vehicle_id: vehicleId || null,
        }),
      });
      setTarget(null);
      setReason("");
      setNotes("");
      setSuccess(`Registration ${target.registration_number} updated (${action}).`);
      load();
    } catch (err: any) {
      setError(err.message || "Review update failed");
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-bold text-[#0B1628]">Registration Queue</h2>
        <p className="text-xs text-slate-500">Review AI-assisted and direct student submissions, verify documents, and allocate resources.</p>
      </div>
      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel overflow-hidden">
        {loading ? (
          <LoadingTable />
        ) : regs.length === 0 ? (
          <div className="p-5"><EmptyState title="No registrations" description="New student registrations will appear here." /></div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Reg ID</th>
                  <th>Student</th>
                  <th>Course</th>
                  <th>Submitted</th>
                  <th>Docs</th>
                  <th>Fee</th>
                  <th>Payment</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {regs.map((r) => (
                  <tr key={r.id}>
                    <td className="font-mono text-xs font-bold">{r.registration_number}</td>
                    <td>
                      <div className="font-bold">{r.student_name}</div>
                      <div className="text-[11px] text-slate-500">{r.phone}</div>
                    </td>
                    <td>{r.course_name}</td>
                    <td>{formatDate(r.submitted_at || r.created_at)}</td>
                    <td>{r.documents?.length || 0}</td>
                    <td className="font-semibold">{formatCurrency(r.total_fee)}</td>
                    <td><StatusBadge status={r.payment_status} /></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td>
                      <button
                        type="button"
                        onClick={() => {
                          setTarget(r);
                          setAction("Approve");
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

      <Modal open={!!target} title={`Review ${target?.registration_number || ""}`} onClose={() => setTarget(null)}>
        <form onSubmit={submitReview} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Decision</label>
            <select className="fg-select" value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="Approve">Approve</option>
              <option value="Under Review">Under Review</option>
              <option value="Request Documents">Request Additional Documents</option>
              <option value="Reject">Reject</option>
              <option value="Cancel">Cancel</option>
            </select>
          </div>
          {action === "Approve" && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Assign Instructor (optional)</label>
                <select className="fg-select" value={instructorId} onChange={(e) => setInstructorId(e.target.value)}>
                  <option value="">Assign later</option>
                  {instructors.map((i) => (
                    <option key={i.id} value={i.id}>{i.name} ({i.capacity_label})</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Assign Vehicle (optional)</label>
                <select className="fg-select" value={vehicleId} onChange={(e) => setVehicleId(e.target.value)}>
                  <option value="">Assign later</option>
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>{v.name} ({v.category})</option>
                  ))}
                </select>
              </div>
            </>
          )}
          {action === "Reject" && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Rejection Reason</label>
              <textarea className="fg-textarea" value={reason} onChange={(e) => setReason(e.target.value)} required />
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Admin Notes</label>
            <textarea className="fg-textarea" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <button type="submit" className="w-full fg-btn-primary">Apply Decision</button>
        </form>
      </Modal>
    </div>
  );
}
