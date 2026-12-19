"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  CalendarClock,
  CarFront,
  CheckSquare,
  ClipboardList,
  Flag,
  Phone,
  Users,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingGrid } from "@/components/States";

export default function InstructorDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await apiFetch("/instructors/me"));
    } catch (e: any) {
      setError(e.message || "Could not load instructor dashboard");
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

  const { instructor, capacity, stats, assigned_vehicle, upcoming_schedule } = data;
  const maxSeats = capacity.max_students || 5;
  const usedSeats = capacity.active_students || 0;

  return (
    <div className="space-y-5">
      {/* Personalized Automotive Instructor Banner */}
      <section className="fg-card overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-4 fg-media-frame h-48 lg:h-auto">
          <img
            src="/assets/instructors/instructor-portrait.jpg"
            alt={instructor.name}
            style={{ objectPosition: "center 22%" }}
          />
        </div>
        <div className="lg:col-span-8 p-6 flex flex-col justify-between gap-4 bg-[#17191A] text-white">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#F4C900]">
                Instructor Workspace · {instructor.instructor_code}
              </div>
              <h2 className="text-2xl font-extrabold tracking-tight mt-1">{instructor.name}</h2>
              <div className="text-xs text-white/70 mt-1 flex flex-wrap items-center gap-3">
                <span className="inline-flex items-center gap-1">
                  <Phone className="w-3 h-3 text-[#F4C900]" /> {instructor.phone || "No phone"}
                </span>
                <span>Licence: {instructor.licence_number}</span>
                <StatusBadge status={stats.leave_status} />
              </div>
            </div>
            <Link href="/instructor/evaluations" className="fg-btn-yellow" style={{ marginTop: 0 }}>
              + Record Evaluation
            </Link>
          </div>

          {/* Distinctive 5-Student Seat Capacity Positions */}
          <div className="pt-4 border-t border-white/12 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-white/60 mb-2">
                Active Student Allocation ({capacity.label})
              </div>
              <div className="fg-seats-row">
                {Array.from({ length: maxSeats }).map((_, idx) => {
                  const occupied = idx < usedSeats;
                  const isFull = usedSeats >= maxSeats;
                  return (
                    <span
                      key={idx}
                      className={`fg-seat-slot ${
                        occupied
                          ? isFull
                            ? "fg-seat-slot-filled fg-seat-slot-filled-full"
                            : "fg-seat-slot-filled"
                          : ""
                      }`}
                      style={!occupied ? { background: "rgba(255,255,255,0.08)", borderColor: "rgba(255,255,255,0.3)", color: "rgba(255,255,255,0.55)" } : undefined}
                    >
                      {occupied ? `S${idx + 1}` : "+"}
                    </span>
                  );
                })}
              </div>
            </div>
            <div className="grid grid-cols-4 gap-5 text-center">
              {[
                { label: "Today", value: stats.todays_classes },
                { label: "Done", value: stats.completed_classes },
                { label: "Pending", value: stats.pending_evaluations },
                { label: "Tests", value: stats.approaching_tests },
              ].map((s) => (
                <div key={s.label}>
                  <div className="text-xl font-extrabold text-white">{s.value}</div>
                  <div className="text-[10px] uppercase tracking-wider text-white/55">{s.label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 fg-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#E5E5E2] flex items-center justify-between">
            <h3 className="text-sm font-extrabold text-[#17191A] flex items-center gap-2">
              <CalendarClock className="w-4 h-4 text-[#103E32]" /> Upcoming Schedule Timeline
            </h3>
            <Link href="/instructor/schedule" className="text-xs font-bold text-[#103E32] hover:underline">
              Full Timetable →
            </Link>
          </div>
          {upcoming_schedule.length === 0 ? (
            <div className="p-5">
              <EmptyState title="No upcoming classes" description="Scheduled lessons appear here." />
            </div>
          ) : (
            <div className="divide-y divide-[#ECECE8]">
              {upcoming_schedule.map((s: any) => (
                <div key={s.id} className="px-5 py-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="min-w-[96px] text-xs font-mono font-bold text-[#17191A] bg-[#F4C900]/30 px-2.5 py-1 rounded text-center">
                      {s.start_time}–{s.end_time}
                    </div>
                    <div>
                      <div className="text-sm font-bold text-[#17191A]">
                        {s.student_name} · <span className="text-[#777777] font-normal">{s.topic}</span>
                      </div>
                      <div className="text-[11px] text-[#777777]">
                        {formatDate(s.session_date)} · {s.vehicle_name || "No vehicle"}
                      </div>
                    </div>
                  </div>
                  <StatusBadge status={s.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Image-Led Assigned Vehicle Panel */}
        <div className="lg:col-span-4 fg-card overflow-hidden flex flex-col">
          <div className="fg-media-frame h-36">
            <img src="/assets/driving/test-prep.jpg" alt="Assigned training vehicle" />
          </div>
          <div className="p-5 space-y-2.5 text-xs flex-1 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#777777] flex items-center gap-1">
                  <CarFront className="w-3.5 h-3.5 text-[#103E32]" /> Assigned Vehicle
                </span>
                {assigned_vehicle && <StatusBadge status={assigned_vehicle.status} />}
              </div>
              {assigned_vehicle ? (
                <>
                  <div className="text-sm font-extrabold text-[#17191A]">{assigned_vehicle.name}</div>
                  <div className="font-mono text-[#777777]">{assigned_vehicle.registration_number}</div>
                  <div className="grid grid-cols-2 gap-2 pt-3 mt-2 border-t border-[#E5E5E2]">
                    <div><span className="text-[#777777] block">Category</span><strong>{assigned_vehicle.category}</strong></div>
                    <div><span className="text-[#777777] block">Next Service</span><strong>{formatDate(assigned_vehicle.next_service_date)}</strong></div>
                    <div><span className="text-[#777777] block">Insurance</span><strong>{formatDate(assigned_vehicle.insurance_expiry)}</strong></div>
                    <div><span className="text-[#777777] block">Pollution</span><strong>{formatDate(assigned_vehicle.pollution_expiry)}</strong></div>
                  </div>
                </>
              ) : (
                <p className="text-[#777777] mt-2">No vehicle currently assigned.</p>
              )}
            </div>
            <Link href="/instructor/vehicles" className="w-full fg-btn-enrol mt-3">
              Report Defect / Fuel Log
            </Link>
          </div>
        </div>
      </div>

      {/* Quick Action Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "Assigned Roster", sub: `${usedSeats}/${maxSeats} seats filled`, href: "/instructor/students", icon: Users },
          { label: "Mark Attendance", sub: "Daily session log", href: "/instructor/schedule", icon: CheckSquare },
          { label: "10-Skill Evals", sub: `${stats.pending_evaluations} pending`, href: "/instructor/evaluations", icon: ClipboardList },
          { label: "Upcoming Tests", sub: `${stats.approaching_tests} learners`, href: "/instructor/students", icon: Flag },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Link key={item.label} href={item.href} className="fg-card p-4 hover:border-[#17191A] transition flex items-center gap-3">
              <div className="w-9 h-9 rounded bg-[#103E32]/10 text-[#103E32] flex items-center justify-center flex-shrink-0">
                <Icon className="w-4 h-4" />
              </div>
              <div>
                <div className="text-xs font-extrabold text-[#17191A]">{item.label}</div>
                <div className="text-[11px] text-[#777777]">{item.sub}</div>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
