"use client";

import React, { useEffect, useMemo, useState } from "react";
import { AlertTriangle, Plus, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { EmptyState, ErrorBanner, LoadingGrid, SuccessBanner } from "@/components/States";

function vehiclePhoto(v: any): string {
  const cat = (v.category || "").toLowerCase();
  if (v.is_accessible) return "/assets/accessibility/adapted-cockpit.jpg";
  if (cat === "2w-auto") return "/assets/courses/scooter.jpg";
  if (cat === "2w-manual") return "/assets/courses/motorcycle.jpg";
  if (cat === "hmv") return "/assets/courses/heavy-vehicle.jpg";
  if (v.status === "In Use") return "/assets/hero/hero-driving.jpg";
  if (v.status === "Maintenance") return "/assets/driving/test-prep.jpg";
  return "/assets/fleet/fleet-lineup.jpg";
}

export default function AdminVehiclesPage() {
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [detail, setDetail] = useState<any>(null);
  const [open, setOpen] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({
    vehicle_code: "",
    name: "",
    registration_number: "",
    category: "LMV",
    transmission: "Manual",
    fuel_type: "Petrol",
    is_accessible: false,
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch("/vehicles");
      setVehicles(res.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load fleet");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = useMemo(() => {
    return vehicles.filter((v) => {
      if (categoryFilter !== "All" && v.category !== categoryFilter) return false;
      if (statusFilter !== "All" && v.status !== statusFilter) return false;
      if (search.trim()) {
        const hay = `${v.name} ${v.registration_number} ${v.assigned_instructor_name || ""}`.toLowerCase();
        if (!hay.includes(search.toLowerCase())) return false;
      }
      return true;
    });
  }, [vehicles, categoryFilter, statusFilter, search]);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/vehicles", { method: "POST", body: JSON.stringify(form) });
      setOpen(false);
      setSuccess("Vehicle added to fleet inventory.");
      load();
    } catch (err: any) {
      setError(err.message || "Could not add vehicle");
    }
  };

  const viewDetail = async (id: string) => {
    setDetail(await apiFetch(`/vehicles/${id}`));
  };

  const updateStatus = async (id: string, status: string) => {
    await apiFetch(`/vehicles/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    setSuccess("Vehicle status updated.");
    load();
  };

  return (
    <div className="space-y-6">
      {/* Volkswagen-Inspired Fleet Discovery Header */}
      <section className="fg-portal-hero" style={{ minHeight: 190 }}>
        <img src="/assets/fleet/fleet-lineup.jpg" alt="Academy fleet inventory" className="fg-portal-hero-media" />
        <div className="fg-scrim-hero" aria-hidden="true" />
        <div className="fg-portal-hero-inner">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#F4C900]">
              Fleet Discovery &amp; Compliance
            </span>
            <h2 className="text-2xl lg:text-3xl font-extrabold text-white mt-1">
              {vehicles.length} Fleet Vehicles
            </h2>
            <p className="text-xs text-white/75 mt-1">
              Live expiry monitoring for insurance, fitness, pollution certificates &amp; servicing. GPS displays real connection state only.
            </p>
          </div>
          <button type="button" onClick={() => setOpen(true)} className="fg-btn-yellow" style={{ marginTop: 0 }}>
            <Plus className="w-4 h-4" /> Add Vehicle
          </button>
        </div>
      </section>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      {/* VW-Style Filter Bar */}
      <div className="fg-filter-bar" style={{ marginBottom: 0 }}>
        <div className="fg-filter-tabs">
          {["All", "LMV", "2W-Manual", "2W-Auto", "HMV"].map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategoryFilter(cat)}
              className={`fg-filter-tab ${categoryFilter === cat ? "fg-filter-tab-active" : ""}`}
            >
              {cat}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-[#777777] absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              className="fg-input pl-8 py-1.5 text-xs w-48"
              placeholder="Search model or reg #..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="fg-select py-1.5 text-xs w-36"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="All">All Statuses</option>
            <option value="Available">Available</option>
            <option value="In Use">In Use</option>
            <option value="Maintenance">Maintenance</option>
            <option value="Unavailable">Unavailable</option>
          </select>
        </div>
      </div>

      {/* Image-Led Vehicle Inventory Grid */}
      {loading ? (
        <LoadingGrid rows={6} />
      ) : filtered.length === 0 ? (
        <EmptyState title="No vehicles match your filter" description="Adjust category, status, or search terms to view fleet inventory." />
      ) : (
        <div className="fg-fleet-grid">
          {filtered.map((v) => (
            <article key={v.id} className="fg-vehicle-tile">
              <div className="fg-vehicle-photo">
                <img src={vehiclePhoto(v)} alt={v.name} />
                <div className="absolute top-2.5 left-2.5 flex items-center gap-1.5">
                  <StatusBadge status={v.status} />
                  {v.is_accessible && (
                    <span className="fg-badge" style={{ background: "#103E32", color: "#F4C900" }}>
                      Accessible
                    </span>
                  )}
                </div>
              </div>

              <div className="fg-vehicle-body">
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="font-bold uppercase tracking-wider text-[#103E32]">{v.category}</span>
                  <span className="font-mono text-[#777777]">{v.registration_number}</span>
                </div>
                <h3 className="text-base font-extrabold text-[#17191A] leading-tight">{v.name}</h3>
                <div className="text-xs text-[#777777]">
                  {v.fuel_type} · {v.transmission} · {v.odometer_km?.toLocaleString()} km
                </div>
                <div className="text-xs text-[#444749]">
                  Instructor: <strong>{v.assigned_instructor_name || "Unassigned"}</strong>
                </div>
                <div className="text-[11px] text-[#777777]">
                  GPS: <strong>{v.gps_status}</strong>
                </div>

                {v.alerts?.length > 0 ? (
                  <div className="pt-2 border-t border-[#ECECE8] space-y-1">
                    {v.alerts.slice(0, 2).map((a: any, i: number) => (
                      <div key={i} className={`flex items-center gap-1 text-[11px] font-semibold ${a.severity === "expired" ? "text-rose-700" : "text-amber-700"}`}>
                        <AlertTriangle className="w-3 h-3" /> {a.type} ({a.severity})
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="pt-2 border-t border-[#ECECE8] text-[11px] font-semibold text-emerald-700">
                    All compliance certificates current
                  </div>
                )}

                <div className="pt-3 mt-auto flex items-center justify-between gap-2">
                  <select
                    className="fg-select text-xs py-1 w-32"
                    value={v.status}
                    onChange={(e) => updateStatus(v.id, e.target.value)}
                  >
                    <option>Available</option>
                    <option>In Use</option>
                    <option>Maintenance</option>
                    <option>Unavailable</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => viewDetail(v.id)}
                    className="text-xs font-extrabold text-[#17191A] underline underline-offset-4 hover:text-[#103E32]"
                  >
                    Open Workspace →
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <Modal open={open} title="Add Fleet Vehicle" onClose={() => setOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input className="fg-input" placeholder="Code (VEH-006)" value={form.vehicle_code} onChange={(e) => setForm({ ...form, vehicle_code: e.target.value })} required />
            <input className="fg-input" placeholder="Reg # (KL-07-...)" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} required />
          </div>
          <input className="fg-input" placeholder="Vehicle Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <div className="grid grid-cols-3 gap-2">
            <select className="fg-select" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option>LMV</option><option>2W-Manual</option><option>2W-Auto</option><option>HMV</option>
            </select>
            <select className="fg-select" value={form.transmission} onChange={(e) => setForm({ ...form, transmission: e.target.value })}>
              <option>Manual</option><option>Automatic</option>
            </select>
            <select className="fg-select" value={form.fuel_type} onChange={(e) => setForm({ ...form, fuel_type: e.target.value })}>
              <option>Petrol</option><option>Diesel</option><option>CNG</option><option>Electric</option>
            </select>
          </div>
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={form.is_accessible} onChange={(e) => setForm({ ...form, is_accessible: e.target.checked })} />
            Equipped for accessibility / special care training
          </label>
          <button type="submit" className="w-full fg-btn-yellow" style={{ marginTop: 0, justifyContent: "center" }}>
            Save Vehicle
          </button>
        </form>
      </Modal>

      <Modal open={!!detail} title={detail ? `${detail.name} · Vehicle Workspace` : ""} onClose={() => setDetail(null)} maxWidth="max-w-2xl">
        {detail && (
          <div className="space-y-4 text-xs">
            <div className="fg-media-frame h-44 rounded overflow-hidden">
              <img src={vehiclePhoto(detail)} alt={detail.name} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3.5 bg-[#FAFAF8] rounded border border-[#E5E5E2]">
              <div><span className="text-[#777777] block">Insurance Exp</span><strong>{formatDate(detail.insurance_expiry)}</strong></div>
              <div><span className="text-[#777777] block">Fitness Exp</span><strong>{formatDate(detail.fitness_expiry)}</strong></div>
              <div><span className="text-[#777777] block">Pollution Exp</span><strong>{formatDate(detail.pollution_expiry)}</strong></div>
              <div><span className="text-[#777777] block">Next Service</span><strong>{formatDate(detail.next_service_date)}</strong></div>
            </div>
            <div>
              <h4 className="font-bold text-[#17191A] mb-2">Maintenance &amp; Defect History</h4>
              {detail.maintenance_history?.length === 0 ? (
                <p className="text-[#777777]">No maintenance logs recorded.</p>
              ) : (
                <div className="space-y-2">
                  {detail.maintenance_history?.map((m: any) => (
                    <div key={m.id} className="p-3 border border-[#E5E5E2] rounded flex justify-between gap-3">
                      <div>
                        <div className="font-bold text-[#17191A]">{m.title}</div>
                        <div className="text-[#777777]">{m.report_type} · {formatDate(m.service_date)}</div>
                      </div>
                      <StatusBadge status={m.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
