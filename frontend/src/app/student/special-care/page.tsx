"use client";

import React, { useEffect, useState } from "react";
import { Accessibility } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

const CATEGORIES = [
  "Hand-operated driving controls",
  "Pedal extensions",
  "Extra seat cushions & lumbar support",
  "Steering adaptations",
  "Additional training sessions",
  "Accessible vehicle allocation",
  "Special instructor assistance",
  "Other accessibility requirements",
];

export default function SpecialCarePage() {
  const [equipment, setEquipment] = useState<any[]>([]);
  const [requests, setRequests] = useState<any[]>([]);
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [equipmentId, setEquipmentId] = useState("");
  const [preferredSchedule, setPreferredSchedule] = useState("Morning (09:00-11:00)");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const [eq, reqs] = await Promise.all([
        apiFetch("/special-care/equipment"),
        apiFetch("/special-care/me"),
      ]);
      setEquipment(eq.items || []);
      setRequests(reqs.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load special care details");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (description.trim().length < 5) {
      setError("Please describe your accessibility requirement.");
      return;
    }
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      await apiFetch("/special-care", {
        method: "POST",
        body: JSON.stringify({
          request_category: category,
          description,
          equipment_id: equipmentId || null,
          preferred_schedule: preferredSchedule,
        }),
      });
      setDescription("");
      setSuccess("Accessibility request submitted for qualified staff review.");
      load();
    } catch (err: any) {
      setError(err.message || "Failed to submit request");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Image-Led Accessibility Hero */}
      <section className="fg-portal-hero" style={{ minHeight: 220 }}>
        <img
          src="/assets/accessibility/adapted-cockpit.jpg"
          alt="Accessible right-hand-drive cockpit fitted with spinner knob, hand control lever, and lumbar cushion"
          className="fg-portal-hero-media"
        />
        <div className="fg-scrim-hero" aria-hidden="true" />
        <div className="fg-portal-hero-inner">
          <div className="max-w-xl">
            <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#F4C900] flex items-center gap-1.5 mb-2">
              <Accessibility className="w-4 h-4" /> Special Care &amp; Accessibility
            </div>
            <h2 className="text-2xl lg:text-3xl font-extrabold text-white tracking-tight">
              Adapted controls &amp; specialist support, tailored to you.
            </h2>
            <p className="text-xs text-white/80 mt-2 leading-relaxed">
              Qualified instructors assess vehicle compatibility and reserve ergonomic adaptations
              before any additional service cost is confirmed.
            </p>
          </div>
        </div>
      </section>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <form onSubmit={submit} className="lg:col-span-5 fg-card p-6 space-y-4">
          <h3 className="text-sm font-extrabold text-[#17191A]">Submit Accessibility Request</h3>
          <div>
            <label className="block text-xs font-bold text-[#17191A] mb-1">Request Category</label>
            <select className="fg-select" value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-[#17191A] mb-1">Optional Equipment</label>
            <select className="fg-select" value={equipmentId} onChange={(e) => setEquipmentId(e.target.value)}>
              <option value="">No specific equipment selected</option>
              {equipment.map((eq) => (
                <option key={eq.id} value={eq.id}>
                  {eq.name} ({eq.quantity_available} avail · +{formatCurrency(eq.additional_fee)})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-[#17191A] mb-1">Preferred Schedule</label>
            <input className="fg-input" value={preferredSchedule} onChange={(e) => setPreferredSchedule(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-bold text-[#17191A] mb-1">Description</label>
            <textarea
              className="fg-textarea min-h-[100px]"
              placeholder="Share details so we can prepare a compatible vehicle and instructor..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
          <button type="submit" disabled={submitting} className="w-full fg-btn-yellow" style={{ marginTop: 0, justifyContent: "center" }}>
            {submitting ? "Submitting..." : "Submit Request"}
          </button>
        </form>

        <div className="lg:col-span-7 space-y-5">
          <div className="fg-card p-6">
            <h3 className="text-sm font-extrabold text-[#17191A] mb-3">Available Adapted Equipment</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {equipment.map((eq) => (
                <div key={eq.id} className="p-4 border border-[#E5E5E2] bg-[#FAFAF8] rounded">
                  <div className="flex justify-between items-start gap-2">
                    <div className="text-xs font-bold text-[#17191A]">{eq.name}</div>
                    <span className="text-xs font-extrabold text-[#103E32]">+{formatCurrency(eq.additional_fee)}</span>
                  </div>
                  <p className="text-[11px] text-[#777777] mt-1">{eq.description}</p>
                  <div className="text-[10px] font-bold text-[#444749] mt-2">
                    Available: {eq.quantity_available}/{eq.quantity_total} · {eq.compatible_vehicle_categories}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="fg-card p-6">
            <h3 className="text-sm font-extrabold text-[#17191A] mb-3">My Requests</h3>
            {requests.length === 0 ? (
              <EmptyState title="No accessibility requests" description="Your submitted support requests appear here." />
            ) : (
              <div className="space-y-3">
                {requests.map((r) => (
                  <div key={r.id} className="border border-[#E5E5E2] rounded p-4 bg-[#FAFAF8]">
                    <div className="flex flex-wrap justify-between items-center gap-2">
                      <span className="text-sm font-bold text-[#17191A]">{r.request_category}</span>
                      <StatusBadge status={r.status} />
                    </div>
                    <p className="text-xs text-[#555] mt-1">{r.description}</p>
                    <div className="flex flex-wrap gap-4 mt-2 text-[11px] text-[#777777]">
                      <span>Submitted: {formatDate(r.created_at)}</span>
                      <span>Additional Cost: {formatCurrency(r.additional_cost)}</span>
                      {r.assigned_vehicle_name && <span>Vehicle: {r.assigned_vehicle_name}</span>}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
