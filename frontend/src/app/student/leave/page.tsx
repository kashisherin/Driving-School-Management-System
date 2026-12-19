"use client";

import React, { useEffect, useState } from "react";
import { CalendarOff, Zap } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function StudentLeavePage() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [leaves, setLeaves] = useState<any[]>([]);
  const [slots, setSlots] = useState<any[]>([]);
  const [selectedSession, setSelectedSession] = useState("");
  const [reason, setReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [bookingId, setBookingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [sched, lv, sl] = await Promise.all([
        apiFetch("/students/me/schedule"),
        apiFetch("/student-leaves/me"),
        apiFetch("/slots/available"),
      ]);
      const upcoming = (sched.items || []).filter((s: any) => s.status === "Scheduled");
      setSessions(upcoming);
      if (upcoming.length && !selectedSession) setSelectedSession(upcoming[0].id);
      setLeaves(lv.items || []);
      setSlots(sl.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load leave & slot data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submitLeave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSession || reason.trim().length < 3) {
      setError("Select an upcoming class and enter a valid reason.");
      return;
    }
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      await apiFetch("/student-leaves", {
        method: "POST",
        body: JSON.stringify({ session_id: selectedSession, reason }),
      });
      setReason("");
      setSuccess("Leave request submitted for administrator review.");
      load();
    } catch (err: any) {
      setError(err.message || "Failed to submit leave request");
    } finally {
      setSubmitting(false);
    }
  };

  const cancelLeave = async (id: string) => {
    setError("");
    setSuccess("");
    try {
      await apiFetch(`/student-leaves/${id}/cancel`, { method: "PATCH" });
      setSuccess("Leave request cancelled.");
      load();
    } catch (err: any) {
      setError(err.message || "Could not cancel request");
    }
  };

  const bookSlot = async (slotId: string) => {
    setBookingId(slotId);
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch("/slots/book", {
        method: "POST",
        body: JSON.stringify({ time_slot_id: slotId }),
      });
      setSuccess(
        `Slot confirmed for ${formatDate(res.session_date)} (${res.start_time} – ${res.end_time}).`
      );
      load();
    } catch (err: any) {
      setError(err.message || "Slot booking conflict — another student may have claimed it.");
      load();
    } finally {
      setBookingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Request Leave Form */}
        <form onSubmit={submitLeave} className="lg:col-span-5 fg-panel p-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#0F223D]">
            <CalendarOff className="w-4 h-4 text-teal-700" /> Request Class Leave
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Upcoming Scheduled Class
            </label>
            <select
              className="fg-select"
              value={selectedSession}
              onChange={(e) => setSelectedSession(e.target.value)}
            >
              {sessions.length === 0 && <option value="">No upcoming classes available</option>}
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {formatDate(s.session_date)} · {s.start_time}–{s.end_time} ({s.topic})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Reason</label>
            <textarea
              className="fg-textarea min-h-[90px]"
              placeholder="Briefly explain why you need leave..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
          <button
            type="submit"
            disabled={submitting || sessions.length === 0}
            className="w-full fg-btn-primary disabled:opacity-50"
          >
            {submitting ? "Submitting..." : "Submit Leave Request"}
          </button>
          <p className="text-[11px] text-slate-500">
            Approved leave automatically releases the slot so eligible students can claim it safely
            via atomic database booking.
          </p>
        </form>

        {/* Open Released Slots */}
        <div className="lg:col-span-7 fg-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-[#0F223D] flex items-center gap-1.5">
                <Zap className="w-4 h-4 text-teal-700" /> Released & Open Slots (Instant Claim)
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                First-successful-booking enforced atomically — zero double booking.
              </p>
            </div>
          </div>
          {loading ? (
            <LoadingTable />
          ) : slots.length === 0 ? (
            <EmptyState
              title="No open slots right now"
              description="When another student's leave is approved, you'll be notified here immediately."
            />
          ) : (
            <div className="space-y-2.5">
              {slots.map((sl) => (
                <div
                  key={sl.id}
                  className="p-3.5 rounded-lg border border-[#E7E2DA] bg-[#FAF8F5] flex flex-wrap items-center justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-[#0F223D]">
                        {formatDate(sl.slot_date)} · {sl.start_time} – {sl.end_time}
                      </span>
                      <span className="fg-badge fg-badge-info">{sl.vehicle_category}</span>
                      {sl.is_released_slot && (
                        <span className="fg-badge fg-badge-success">Released</span>
                      )}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {sl.instructor_name || "Instructor TBD"} · {sl.vehicle_name || "Vehicle TBD"}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={bookingId === sl.id}
                    onClick={() => bookSlot(sl.id)}
                    className="fg-btn-primary text-xs"
                  >
                    {bookingId === sl.id ? "Booking..." : "Claim Slot"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Leave History Table */}
      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-[#E7E2DA]">
          <h3 className="text-sm font-bold text-[#0F223D]">My Leave Requests</h3>
        </div>
        {leaves.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No leave requests" description="Your submitted requests will appear here." />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Time</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {leaves.map((lv) => (
                  <tr key={lv.id}>
                    <td className="font-semibold">{formatDate(lv.leave_date)}</td>
                    <td>{lv.session_time || "—"}</td>
                    <td>{lv.reason}</td>
                    <td><StatusBadge status={lv.status} /></td>
                    <td>
                      {lv.status === "Pending" ? (
                        <button
                          type="button"
                          onClick={() => cancelLeave(lv.id)}
                          className="text-xs font-semibold text-rose-700 hover:underline"
                        >
                          Cancel
                        </button>
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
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
