"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { AnnouncementBar } from "@/components/home/AnnouncementBar";
import { PublicNavbar } from "@/components/home/PublicNavbar";

interface CourseItem {
  id: string;
  code: string;
  name: string;
  licence_category: string;
  description?: string | null;
  duration_days: number;
  total_sessions: number;
  session_duration_minutes: number;
  base_fee: number;
  additional_charges: number;
  total_fee: number;
  features?: string | null;
  eligibility_info?: string | null;
  available_schedules?: string | null;
}

const FILTER_TABS = ["All", "Two-Wheeler", "Car", "Heavy Vehicle", "Combo"];

function matchTab(c: CourseItem, tab: string): boolean {
  if (tab === "All") return true;
  const hay = `${c.name} ${c.licence_category} ${c.code}`.toLowerCase();
  if (tab === "Two-Wheeler") return hay.includes("mcw") || hay.includes("two-wheeler") || hay.includes("scooter") || hay.includes("motorcycle");
  if (tab === "Car") return hay.includes("lmv") && !hay.includes("combo");
  if (tab === "Heavy Vehicle") return hay.includes("hmv") || hay.includes("heavy") || hay.includes("transport");
  if (tab === "Combo") return hay.includes("combo") || hay.includes("multiple");
  return true;
}

function getCourseMedia(c: CourseItem): { src: string; flip?: boolean } {
  const hay = `${c.name} ${c.licence_category} ${c.code}`.toLowerCase();
  if (hay.includes("mcwog") || hay.includes("without gear") || hay.includes("scooter")) {
    return { src: "/assets/courses/scooter.jpg" };
  }
  if (hay.includes("mcwg") || hay.includes("with gear") || hay.includes("motorcycle")) {
    return { src: "/assets/courses/motorcycle.jpg" };
  }
  if (hay.includes("hmv") || hay.includes("heavy") || hay.includes("transport")) {
    return { src: "/assets/courses/heavy-vehicle.jpg" };
  }
  if (hay.includes("combo") || hay.includes("multiple")) {
    return { src: "/assets/driving/test-prep.jpg" };
  }
  return { src: "/assets/courses/car-cockpit.jpg", flip: true };
}

export default function CourseDiscoveryPage() {
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("All");
  const [sort, setSort] = useState("fee_asc");

  useEffect(() => {
    apiFetch<{ items: CourseItem[] }>("/courses")
      .then((res) => setCourses(res.items || []))
      .catch(() => setCourses([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const list = courses.filter((c) => matchTab(c, tab));
    return [...list].sort((a, b) => {
      if (sort === "fee_desc") return b.total_fee - a.total_fee;
      if (sort === "sessions_desc") return b.total_sessions - a.total_sessions;
      return a.total_fee - b.total_fee;
    });
  }, [courses, tab, sort]);

  return (
    <div className="min-h-screen bg-[#FAFAF8] text-[#17191A]">
      <AnnouncementBar />
      <PublicNavbar />

      {/* Editorial Banner */}
      <section className="fg-portal-hero" style={{ borderRadius: 0, minHeight: 280 }}>
        <img
          src="/assets/fleet/fleet-lineup.jpg"
          alt="FirstGear 360 training fleet lined up outside the academy"
          className="fg-portal-hero-media"
        />
        <div className="fg-scrim-hero" aria-hidden="true" />
        <div className="fg-container" style={{ position: "relative", zIndex: 2, paddingTop: "3.5rem", paddingBottom: "2.75rem" }}>
          <span className="fg-section-label" style={{ color: "#F4C900" }}>
            Course Discovery
          </span>
          <h1 className="fg-hero-headline" style={{ maxWidth: 640, marginBottom: "0.75rem" }}>
            Compare every verified training program.
          </h1>
          <p className="text-sm text-white/80 max-w-xl">
            Live fees, duration, included sessions, and eligibility sourced directly from the
            FirstGear 360 course database — no hidden surprises.
          </p>
        </div>
      </section>

      <main className="fg-container py-14 space-y-16">
        <section>
          <div className="fg-filter-bar">
            <div className="fg-filter-tabs" role="tablist" aria-label="Course category filter">
              {FILTER_TABS.map((t) => (
                <button
                  key={t}
                  type="button"
                  role="tab"
                  aria-selected={tab === t}
                  onClick={() => setTab(t)}
                  className={`fg-filter-tab ${tab === t ? "fg-filter-tab-active" : ""}`}
                >
                  {t}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2 text-xs">
              <span className="font-semibold text-[#777777]">Sort by:</span>
              <select
                className="fg-select py-1.5 text-xs w-44"
                value={sort}
                onChange={(e) => setSort(e.target.value)}
              >
                <option value="fee_asc">Fee: Low to High</option>
                <option value="fee_desc">Fee: High to Low</option>
                <option value="sessions_desc">Most Sessions</option>
              </select>
            </div>
          </div>

          {loading ? (
            <div className="fg-courses-grid">
              {[0, 1, 2].map((i) => <div key={i} className="fg-skeleton h-80 w-full" />)}
            </div>
          ) : (
            <div className="fg-courses-grid">
              {filtered.map((c) => {
                const media = getCourseMedia(c);
                return (
                  <article key={c.id} className="fg-course-item">
                    <div className="fg-course-thumb">
                      <img src={media.src} alt={c.name} className={media.flip ? "scale-x-[-1]" : undefined} />
                    </div>
                    <div className="fg-course-meta-row">
                      <span className="fg-course-cat">{c.licence_category}</span>
                      <span className="fg-course-fee">{formatCurrency(c.total_fee)}</span>
                    </div>
                    <h2 className="fg-course-title">{c.name}</h2>
                    <p className="fg-course-desc">{c.description}</p>
                    {c.features && (
                      <div className="text-xs text-[#444749] mb-4 flex items-start gap-1.5">
                        <Check className="w-3.5 h-3.5 text-[#103E32] flex-shrink-0 mt-0.5" />
                        <span>{c.features}</span>
                      </div>
                    )}
                    <div className="fg-course-footer">
                      <span>{c.total_sessions} sessions · {c.duration_days} days</span>
                      <Link href="/login?mode=register" className="inline-flex items-center gap-1 underline underline-offset-4">
                        Enrol <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        {/* Side-by-Side Comparison Matrix */}
        <section>
          <span className="fg-section-label">Side-by-Side Matrix</span>
          <h2 className="fg-section-heading" style={{ marginBottom: "1.5rem" }}>
            Course comparison table
          </h2>
          <div className="overflow-x-auto">
            <table className="fg-compare-table">
              <thead>
                <tr>
                  <th>Course</th>
                  <th>Category</th>
                  <th>Duration</th>
                  <th>Sessions</th>
                  <th>Base Fee</th>
                  <th>Add. Charges</th>
                  <th>Total Fee</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((c) => (
                  <tr key={c.id}>
                    <td className="font-bold text-[#17191A]">{c.name}</td>
                    <td>{c.licence_category}</td>
                    <td>{c.duration_days} days</td>
                    <td>{c.total_sessions} ({c.session_duration_minutes}m)</td>
                    <td>{formatCurrency(c.base_fee)}</td>
                    <td>{formatCurrency(c.additional_charges)}</td>
                    <td className="font-extrabold text-[#17191A]">{formatCurrency(c.total_fee)}</td>
                    <td>
                      <Link href="/login?mode=register" className="text-xs font-bold text-[#103E32] underline">
                        Apply →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
