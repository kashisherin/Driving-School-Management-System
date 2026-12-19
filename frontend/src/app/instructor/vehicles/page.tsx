"use client";

import React, { useEffect, useState } from "react";
import { CarFront } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

export default function InstructorVehiclesPage() {
  const [vehicle, setVehicle] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [reportType, setReportType] = useState("Defect");
  const [severity, setSeverity] = useState("Medium");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [cost, setCost] = useState("");
  const [fuelLiters, setFuelLiters] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const res = await apiFetch("/instructors/me/vehicle-reports");
      setVehicle(res.vehicle);
      setReports(res.reports || []);
    } catch (e: any) {
      setError(e.message || "Failed to load vehicle data");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/instructors/me/vehicle-reports", {
        method: "POST",
        body: JSON.stringify({
          report_type: reportType,
          severity,
          title,
          description,
          cost: cost ? Number(cost) : null,
          fuel_liters: fuelLiters ? Number(fuelLiters) : null,
        }),
      });
      setTitle("");
      setDescription("");
      setCost("");
      setFuelLiters("");
      setSuccess(`${reportType} report submitted and administrators notified.`);
      load();
    } catch (err: any) {
      setError(err.message || "Could not submit report");
    }
  };

  return (
    <div className="space-y-5">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      {!vehicle ? (
        <EmptyState title="No vehicle assigned" description="An administrator must assign a training vehicle before reporting defects or fuel." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-5 space-y-4">
            <div className="fg-panel p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-[#1C2331] flex items-center gap-1.5">
                  <CarFront className="w-4 h-4 text-blue-600" /> {vehicle.name}
                </span>
                <StatusBadge status={vehicle.status} />
              </div>
              <div className="font-mono text-slate-600">{vehicle.registration_number} · {vehicle.fuel_type}</div>
              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-200">
                <div>Odometer: <strong>{vehicle.odometer_km} km</strong></div>
                <div>Next Service: <strong>{formatDate(vehicle.next_service_date)}</strong></div>
                <div>Insurance: <strong>{formatDate(vehicle.insurance_expiry)}</strong></div>
                <div>Pollution: <strong>{formatDate(vehicle.pollution_expiry)}</strong></div>
              </div>
            </div>

            <form onSubmit={submit} className="fg-panel p-4 space-y-3">
              <h3 className="text-sm font-bold text-[#1C2331]">Submit Defect / Fuel / Incident Report</h3>
              <div className="grid grid-cols-2 gap-2.5">
                <select className="fg-select" value={reportType} onChange={(e) => setReportType(e.target.value)}>
                  <option>Defect</option>
                  <option>Fuel</option>
                  <option>Maintenance</option>
                  <option>Incident</option>
                </select>
                <select className="fg-select" value={severity} onChange={(e) => setSeverity(e.target.value)}>
                  <option>Low</option>
                  <option>Medium</option>
                  <option>High</option>
                  <option>Critical</option>
                </select>
              </div>
              <input className="fg-input" placeholder="Short title (e.g., Clutch squeak / Refuel 20L)" value={title} onChange={(e) => setTitle(e.target.value)} required />
              <textarea className="fg-textarea min-h-[70px]" placeholder="Details..." value={description} onChange={(e) => setDescription(e.target.value)} />
              <div className="grid grid-cols-2 gap-2.5">
                <input type="number" step="0.01" className="fg-input" placeholder="Cost (INR)" value={cost} onChange={(e) => setCost(e.target.value)} />
                <input type="number" step="0.1" className="fg-input" placeholder="Fuel Liters" value={fuelLiters} onChange={(e) => setFuelLiters(e.target.value)} />
              </div>
              <button type="submit" className="w-full fg-btn-primary">Submit Report</button>
            </form>
          </div>

          <div className="lg:col-span-7 fg-panel overflow-hidden">
            <div className="px-4 py-3 border-b border-[#D9DEE6]">
              <h3 className="text-sm font-bold text-[#1C2331]">Recent Reports</h3>
            </div>
            {reports.length === 0 ? (
              <div className="p-5"><EmptyState title="No reports filed" description="Defect, fuel, and maintenance entries for your vehicle appear here." /></div>
            ) : (
              <div className="fg-table-wrap">
                <table className="fg-table fg-table-compact">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Type</th>
                      <th>Title</th>
                      <th>Severity</th>
                      <th>Cost / Fuel</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((r) => (
                      <tr key={r.id}>
                        <td>{formatDate(r.service_date)}</td>
                        <td className="font-semibold">{r.report_type}</td>
                        <td>{r.title}</td>
                        <td><StatusBadge status={r.severity} /></td>
                        <td>
                          {r.cost ? formatCurrency(r.cost) : ""}
                          {r.fuel_liters ? ` ${r.fuel_liters}L` : ""}
                        </td>
                        <td><StatusBadge status={r.status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
