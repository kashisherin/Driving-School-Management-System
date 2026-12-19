"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDateTime } from "@/lib/format";
import { ErrorBanner, LoadingGrid } from "@/components/States";

const PIE_COLORS = ["#103E32", "#F4C900", "#17191A", "#4A7C6F", "#9CA3AF"];

export default function AdminDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await apiFetch("/admin/dashboard"));
    } catch (e: any) {
      setError(e.message || "Failed to load admin overview");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingGrid rows={6} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const { kpis, charts, recent_activity } = data;

  return (
    <div className="space-y-6">
      {/* BMW × Volkswagen Command Centre Banner */}
      <section className="fg-portal-hero" style={{ minHeight: 220 }}>
        <img
          src="/assets/fleet/fleet-lineup.jpg"
          alt="FirstGear 360 fleet command centre"
          className="fg-portal-hero-media"
        />
        <div className="fg-scrim-hero" aria-hidden="true" />
        <div className="fg-portal-hero-inner">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#F4C900]">
              Operations Command Centre
            </span>
            <h2 className="text-2xl lg:text-3xl font-extrabold text-white tracking-tight mt-1">
              Live academy &amp; fleet overview
            </h2>
            <p className="text-xs text-white/75 mt-1">
              {kpis.active_students} active learners · {kpis.available_vehicles}/{kpis.total_vehicles} vehicles ready · {kpis.pending_registrations} registrations awaiting review
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link href="/admin/registrations" className="fg-btn-yellow" style={{ marginTop: 0 }}>
              Review Queue <ArrowRight className="w-4 h-4" />
            </Link>
            <Link href="/admin/vehicles" className="fg-btn-enrol" style={{ background: "rgba(255,255,255,0.14)", border: "1px solid rgba(255,255,255,0.25)" }}>
              Fleet Inventory
            </Link>
          </div>
        </div>
      </section>

      {/* High-Contrast Horizontal Metric Strip (avoiding repetitive card boxes) */}
      <section className="bg-[#17191A] text-white rounded-md grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 divide-y md:divide-y-0 md:divide-x divide-white/10">
        {[
          { label: "Students", value: kpis.total_students, sub: `${kpis.active_students} active` },
          { label: "Pending Regs", value: kpis.pending_registrations, sub: "Verification queue" },
          { label: "Instructors", value: kpis.total_instructors, sub: `${kpis.available_instructors} available` },
          { label: "Maintenance", value: kpis.vehicles_under_maintenance, sub: `of ${kpis.total_vehicles} vehicles` },
          { label: "Revenue", value: formatCurrency(kpis.total_revenue, kpis.currency), sub: `Due ${formatCurrency(kpis.outstanding_fees, kpis.currency)}` },
          { label: "Upcoming Tests", value: kpis.upcoming_driving_tests, sub: `${kpis.pending_leave_requests} pending leaves` },
        ].map((m) => (
          <div key={m.label} className="p-4 lg:p-5">
            <div className="text-[10px] font-bold uppercase tracking-[0.12em] text-white/55">{m.label}</div>
            <div className="text-xl lg:text-2xl font-extrabold text-white mt-1 tracking-tight">{m.value}</div>
            <div className="text-[11px] text-[#F4C900] mt-0.5">{m.sub}</div>
          </div>
        ))}
      </section>

      {/* Asymmetric Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 fg-card p-6">
          <span className="fg-section-label" style={{ marginBottom: 4 }}>Growth &amp; Revenue</span>
          <h3 className="text-base font-extrabold text-[#17191A] mb-4">Monthly Registrations &amp; Collections</h3>
          <div className="fg-chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.monthly_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e2" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line yAxisId="left" type="monotone" dataKey="registrations" name="Registrations" stroke="#103E32" strokeWidth={2.5} />
                <Line yAxisId="right" type="monotone" dataKey="revenue" name="Revenue (INR)" stroke="#F4C900" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-4 fg-card p-6">
          <span className="fg-section-label" style={{ marginBottom: 4 }}>Mix</span>
          <h3 className="text-base font-extrabold text-[#17191A] mb-4">Course Distribution</h3>
          <div className="fg-chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={charts.course_distribution} dataKey="students" nameKey="category" cx="50%" cy="50%" innerRadius={52} outerRadius={82} paddingAngle={2}>
                  {charts.course_distribution.map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 fg-card p-6">
          <h3 className="text-sm font-extrabold text-[#17191A] mb-4">Instructor Workload (vs 5-Student Cap)</h3>
          <div className="fg-chart-container-sm">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.instructor_workload}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e2" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 5]} allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="assigned" name="Active Students" fill="#103E32" radius={[2, 2, 0, 0]} />
                <Bar dataKey="capacity" name="Max Policy" fill="#d4d4ce" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-3 fg-card p-6">
          <h3 className="text-sm font-extrabold text-[#17191A] mb-4">Vehicle Status</h3>
          <div className="fg-chart-container-sm">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.vehicle_utilisation}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e2" vertical={false} />
                <XAxis dataKey="status" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#17191A" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-4 fg-card p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-extrabold text-[#17191A]">Recent Audit Trail</h3>
            <Link href="/admin/audit-logs" className="text-xs font-bold text-[#103E32] hover:underline">
              All logs →
            </Link>
          </div>
          <div className="space-y-2.5">
            {recent_activity.map((a: any) => (
              <div key={a.id} className="text-xs border-b border-[#ECECE8] last:border-0 pb-2 last:pb-0">
                <div className="flex justify-between gap-2">
                  <span className="font-bold text-[#17191A]">{a.action}</span>
                  <span className="text-[10px] text-[#777777] whitespace-nowrap">{formatDateTime(a.created_at)}</span>
                </div>
                <div className="text-[#777777]">{a.actor} · {a.entity_type}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
