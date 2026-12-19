"use client";

import React, { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingGrid } from "@/components/States";

export default function StudentProgressPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await apiFetch("/students/me/progress"));
    } catch (e: any) {
      setError(e.message || "Failed to load progress data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingGrid rows={4} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const { summary, skill_averages, weak_areas, trend, evaluations, ai_recommendation } = data;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 border-b border-[#E5E5E2] pb-5">
        {[
          { label: "Completion", value: `${summary.completion_percentage}%`, sub: `${summary.classes_completed}/${summary.total_classes} lessons` },
          { label: "Overall Average", value: summary.overall_average !== null ? `${summary.overall_average}/10` : "Pending", sub: "Instructor rated" },
          { label: "Latest Score", value: summary.latest_score !== null ? `${summary.latest_score}/10` : "Pending", sub: "Most recent lesson" },
          { label: "Test Readiness", value: summary.test_readiness, sub: `${summary.pending_classes} pending lessons` },
        ].map((item) => (
          <div key={item.label} className="fg-card p-5">
            <div className="text-[11px] font-bold uppercase tracking-widest text-[#777777]">{item.label}</div>
            <div className="text-2xl font-extrabold text-[#17191A] mt-1">{item.value}</div>
            <div className="text-xs text-[#777777] mt-0.5">{item.sub}</div>
          </div>
        ))}
      </div>

      {/* AI Recommendation Band in Brand Forest Green */}
      <div className="rounded-md p-6 bg-[#103E32] text-white flex items-start gap-4">
        <div className="w-10 h-10 rounded bg-[#F4C900] text-[#17191A] flex items-center justify-center flex-shrink-0">
          <Sparkles className="w-5 h-5" />
        </div>
        <div>
          <div className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#F4C900]">
            AI Performance Analysis · Grounded in Instructor Records
          </div>
          <p className="text-sm text-white/90 mt-1.5 leading-relaxed">
            {ai_recommendation?.recommendation}
          </p>
          <div className="text-[10px] text-white/55 mt-2">
            Engine: {ai_recommendation?.provider}
          </div>
        </div>
      </div>

      {/* Skill Radar + Trend Line */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 fg-card p-6">
          <span className="fg-section-label" style={{ marginBottom: 4 }}>10-Skill Profile</span>
          <h3 className="text-base font-extrabold text-[#17191A] mb-3">Driving Competency Radar</h3>
          <div style={{ width: "100%", height: 320 }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={skill_averages}>
                <PolarGrid stroke="#d4d4ce" />
                <PolarAngleAxis dataKey="label" tick={{ fontSize: 10, fill: "#444749" }} />
                <PolarRadiusAxis angle={30} domain={[0, 10]} tick={{ fontSize: 10 }} />
                <Radar
                  name="Skill Score"
                  dataKey="score"
                  stroke="#103E32"
                  strokeWidth={2}
                  fill="#F4C900"
                  fillOpacity={0.42}
                />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 fg-card p-6">
          <span className="fg-section-label" style={{ marginBottom: 4 }}>Trajectory</span>
          <h3 className="text-base font-extrabold text-[#17191A] mb-3">Historical Progress Trend</h3>
          {trend.length === 0 ? (
            <EmptyState
              title="No evaluation history yet"
              description="Your score trajectory appears once your instructor submits evaluations."
            />
          ) : (
            <div style={{ width: "100%", height: 320 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e2" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="overall_score"
                    stroke="#17191A"
                    strokeWidth={2.5}
                    dot={{ r: 5, fill: "#F4C900", stroke: "#17191A", strokeWidth: 2 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {weak_areas.length > 0 && (
        <div className="fg-card p-4 border-l-4 border-l-[#F4C900] flex flex-wrap items-center gap-3">
          <AlertTriangle className="w-4 h-4 text-amber-700" />
          <span className="text-xs font-extrabold uppercase tracking-wider text-[#17191A]">
            Priority Focus Areas (&lt; 6.5/10):
          </span>
          {weak_areas.map((w: any) => (
            <span key={w.key} className="fg-badge fg-badge-warning">
              {w.label}: {w.score}/10
            </span>
          ))}
        </div>
      )}

      <div className="fg-card p-6">
        <span className="fg-section-label" style={{ marginBottom: 4 }}>Instructor Logbook</span>
        <h3 className="text-base font-extrabold text-[#17191A] mb-4">Evaluation History</h3>
        {evaluations.length === 0 ? (
          <EmptyState title="No evaluations recorded" description="Official instructor assessments appear here." />
        ) : (
          <div className="divide-y divide-[#E5E5E2]">
            {evaluations.map((ev: any) => (
              <div key={ev.id} className="py-4 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div>
                    <div className="text-sm font-bold text-[#17191A]">
                      {formatDate(ev.lesson_date)} · {ev.instructor_name}
                    </div>
                    <div className="text-[11px] text-[#777777]">{ev.duration_minutes} min session</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={ev.lesson_completion_status} />
                    <span className="px-2.5 py-1 rounded bg-[#17191A] text-[#F4C900] text-xs font-extrabold">
                      {ev.overall_score}/10
                    </span>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div><strong className="text-[#17191A]">Comments:</strong> <span className="text-[#555]">{ev.comments || "—"}</span></div>
                  <div><strong className="text-amber-800">Mistakes Observed:</strong> <span className="text-[#555]">{ev.mistakes_observed || "None noted"}</span></div>
                  <div><strong className="text-[#103E32]">Recommended Focus:</strong> <span className="text-[#555]">{ev.recommended_improvement || "—"}</span></div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
