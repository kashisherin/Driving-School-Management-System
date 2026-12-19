"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  CalendarClock,
  CarFront,
  CheckCircle2,
  Clock,
  CreditCard,
  Flag,
  Phone,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDate, initials } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBanner, LoadingGrid } from "@/components/States";

export default function StudentDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await apiFetch("/students/me"));
    } catch (e: any) {
      setError(e.message || "Could not load dashboard");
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

  const { student, instructor, driving, progress, payments } = data;

  return (
    <div className="space-y-6">
      {/* BMW × iTurn Editorial Student Hero Banner */}
      <section className="fg-portal-hero" style={{ minHeight: 290 }}>
        <img
          src="/assets/hero/student-hero.jpg"
          alt="Student driver behind the wheel on a sunlit avenue"
          className="fg-portal-hero-media"
        />
        <div className="fg-scrim-hero" aria-hidden="true" />

        <div className="fg-portal-hero-inner">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-mono font-bold bg-black/50 text-[#F4C900] px-2.5 py-1 rounded border border-white/15">
                {student.registration_id}
              </span>
              <StatusBadge status={student.registration_status} />
              {student.course_category && (
                <span className="text-[11px] font-bold bg-[#103E32] text-white px-2.5 py-1 rounded">
                  {student.course_category}
                </span>
              )}
            </div>
            <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#F4C900]">
              Your journey starts here
            </p>
            <h2 className="text-3xl lg:text-4xl font-extrabold tracking-tight text-white leading-[1.08]">
              Welcome back, {student.name}
            </h2>
            <p className="text-xs sm:text-sm text-white/80">
              {student.course_name || "Complete AI course registration to begin practical sessions."}
              {driving.vehicle_name ? ` · ${driving.vehicle_name}` : ""}
            </p>
          </div>

          <div className="bg-black/55 backdrop-blur-sm border border-white/15 rounded p-4 min-w-[215px]">
            <div className="text-[10px] uppercase tracking-[0.14em] text-[#F4C900] font-bold flex items-center gap-1.5">
              <Flag className="w-3.5 h-3.5" /> Driving Test Countdown
            </div>
            {driving.test_date ? (
              <div className="mt-1.5">
                <div className="text-3xl font-extrabold text-white">
                  {driving.days_remaining >= 0 ? `${driving.days_remaining} days` : "Past"}
                </div>
                <div className="text-xs text-white/75 mt-0.5">{formatDate(driving.test_date)}</div>
                {driving.test_centre && (
                  <div className="text-[11px] text-[#F4C900] mt-1 truncate">{driving.test_centre}</div>
                )}
              </div>
            ) : (
              <div className="mt-2">
                <div className="text-base font-bold text-white">Pending Allocation</div>
                <div className="text-xs text-white/70 mt-0.5">Status: {driving.test_status}</div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Split Editorial Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 space-y-5">
          {/* Progress Section */}
          <div className="fg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <span className="fg-section-label" style={{ marginBottom: 4 }}>Training Progress</span>
                <h3 className="text-lg font-extrabold text-[#17191A]">
                  {progress.classes_completed} of {progress.total_classes} lessons completed
                </h3>
                <p className="text-xs text-[#777777] mt-0.5">
                  Next milestone: <strong className="text-[#17191A]">{progress.next_milestone}</strong>
                </p>
              </div>
              <StatusBadge status={progress.test_readiness} />
            </div>

            <div className="mb-5">
              <div className="flex justify-between text-xs font-bold mb-1.5">
                <span className="text-[#777777]">Course completion</span>
                <span className="text-[#103E32]">{progress.completion_percentage}%</span>
              </div>
              <div className="h-2 bg-[#ECECE8] rounded-full overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.min(100, progress.completion_percentage)}%` }}
                  transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
                  className="h-full bg-[#103E32]"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-[#E5E5E2]">
              {[
                { label: "Completed", value: progress.classes_completed, icon: CheckCircle2 },
                { label: "Remaining", value: progress.remaining_classes, icon: Clock },
                { label: "Latest Score", value: progress.latest_score !== null ? `${progress.latest_score}/10` : "Pending", icon: TrendingUp },
                { label: "Overall Avg", value: progress.overall_average !== null ? `${progress.overall_average}/10` : "Pending", icon: Flag },
              ].map((m) => {
                const Icon = m.icon;
                return (
                  <div key={m.label} className="pt-3">
                    <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#777777]">
                      <Icon className="w-3.5 h-3.5 text-[#103E32]" /> {m.label}
                    </div>
                    <div className="text-2xl font-extrabold text-[#17191A] mt-1">{m.value}</div>
                  </div>
                );
              })}
            </div>

            <div className="mt-5 pt-4 border-t border-[#E5E5E2] flex flex-wrap gap-3">
              <Link href="/student/progress" className="fg-btn-yellow" style={{ marginTop: 0 }}>
                Open 10-Skill Radar <ArrowRight className="w-4 h-4" />
              </Link>
              <Link href="/student/schedule" className="fg-btn-enrol">
                View Timetable
              </Link>
            </div>
          </div>

          {/* Image-Led Driving Assignment Panel */}
          <div className="fg-card overflow-hidden grid grid-cols-1 md:grid-cols-12">
            <div className="md:col-span-5 fg-media-frame fg-media-4x3 md:aspect-auto">
              <img src="/assets/driving/test-prep.jpg" alt="Assigned dual-control training hatchback" />
            </div>
            <div className="md:col-span-7 p-6 flex flex-col justify-between gap-4">
              <div>
                <span className="fg-section-label" style={{ marginBottom: 4 }}>Driving Assignment</span>
                <h3 className="text-lg font-extrabold text-[#17191A]">
                  {driving.vehicle_name || "Vehicle Pending Allocation"}
                </h3>
                {driving.vehicle_registration && (
                  <p className="text-xs font-mono text-[#777777] mt-0.5">{driving.vehicle_registration}</p>
                )}
              </div>
              <div className="grid grid-cols-2 gap-4 text-xs pt-3 border-t border-[#E5E5E2]">
                <div>
                  <div className="text-[#777777] font-semibold flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5 text-[#103E32]" /> Allotted Time
                  </div>
                  <div className="font-bold text-[#17191A] mt-1">{driving.allotted_time || "Pending"}</div>
                </div>
                <div>
                  <div className="text-[#777777] font-semibold flex items-center gap-1">
                    <CalendarClock className="w-3.5 h-3.5 text-[#103E32]" /> Next Lesson
                  </div>
                  {driving.upcoming_lesson ? (
                    <div className="font-bold text-[#17191A] mt-1">
                      {formatDate(driving.upcoming_lesson.date)} · {driving.upcoming_lesson.start_time}
                    </div>
                  ) : (
                    <div className="font-bold text-[#17191A] mt-1">No lesson scheduled</div>
                  )}
                </div>
              </div>
              <Link href="/student/leave" className="text-xs font-bold text-[#103E32] underline underline-offset-4">
                Need leave or want to claim an open slot? →
              </Link>
            </div>
          </div>
        </div>

        {/* Right Column: Instructor Portrait + Fee Ledger */}
        <div className="lg:col-span-4 space-y-5">
          <div className="fg-card overflow-hidden">
            <div className="fg-media-frame h-36">
              <img
                src="/assets/instructors/instructor-portrait.jpg"
                alt={instructor ? `Instructor ${instructor.name}` : "Certified driving instructor"}
                style={{ objectPosition: "center 22%" }}
              />
            </div>
            <div className="p-5 space-y-3">
              <div className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-[#777777]">
                <UserCheck className="w-3.5 h-3.5 text-[#103E32]" /> Assigned Instructor
              </div>
              {instructor ? (
                <>
                  <div>
                    <div className="text-base font-extrabold text-[#17191A]">{instructor.name}</div>
                    <div className="text-xs font-mono text-[#777777]">{instructor.instructor_code}</div>
                  </div>
                  <div className="text-xs text-[#444749] flex items-center gap-2">
                    <Phone className="w-3.5 h-3.5 text-[#103E32]" />
                    <span>{instructor.phone || "Contact pending"}</span>
                  </div>
                  {instructor.specializations && (
                    <div className="text-xs text-[#777777] border-t border-[#E5E5E2] pt-2.5">
                      {instructor.specializations}
                    </div>
                  )}
                </>
              ) : (
                <p className="text-xs text-[#777777]">Assigned once your registration is approved.</p>
              )}
            </div>
          </div>

          <div className="fg-card p-5">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#777777] flex items-center gap-1.5">
                <CreditCard className="w-3.5 h-3.5 text-[#103E32]" /> Fee Ledger
              </span>
              <StatusBadge status={payments.payment_status} />
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-[#777777]">Total Fees</span>
                <span className="font-bold text-[#17191A]">{formatCurrency(payments.total_fees)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#777777]">Amount Paid</span>
                <span className="font-bold text-emerald-700">{formatCurrency(payments.amount_paid)}</span>
              </div>
              <div className="pt-2 border-t border-[#E5E5E2] flex justify-between">
                <span className="font-bold text-[#17191A]">Outstanding</span>
                <span className="font-extrabold text-[#17191A]">{formatCurrency(payments.outstanding_balance)}</span>
              </div>
            </div>
            <Link href="/student/payments" className="mt-4 w-full fg-btn-enrol">
              Invoices &amp; Receipts
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
