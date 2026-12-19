"use client";

import React, { useEffect, useState } from "react";
import { ClipboardCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, SuccessBanner } from "@/components/States";

export default function InstructorEvaluationsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [skills, setSkills] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [studentId, setStudentId] = useState("");
  const [lessonDate, setLessonDate] = useState(new Date().toISOString().slice(0, 10));
  const [duration, setDuration] = useState(60);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [mistakes, setMistakes] = useState("");
  const [comments, setComments] = useState("");
  const [recommendation, setRecommendation] = useState("");
  const [completionStatus, setCompletionStatus] = useState("Completed");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    try {
      const [st, sk, ev] = await Promise.all([
        apiFetch("/instructors/me/students"),
        apiFetch("/evaluations/skills"),
        apiFetch("/evaluations/instructor/me"),
      ]);
      const stItems = st.items || [];
      setStudents(stItems);
      if (stItems.length && !studentId) setStudentId(stItems[0].id);
      const skItems = sk.skills || [];
      setSkills(skItems);
      setScores((prev) => {
        if (Object.keys(prev).length > 0) return prev;
        const next: Record<string, number> = {};
        skItems.forEach((s: any) => { next[s.key] = 7; });
        return next;
      });
      setHistory(ev.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load evaluation module");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!studentId) {
      setError("Select an assigned student.");
      return;
    }
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch("/evaluations", {
        method: "POST",
        body: JSON.stringify({
          student_id: studentId,
          lesson_date: lessonDate,
          duration_minutes: Number(duration),
          scores: skills.map((s) => ({ skill_key: s.key, score: Number(scores[s.key] ?? 7) })),
          mistakes_observed: mistakes,
          comments,
          recommended_improvement: recommendation,
          lesson_completion_status: completionStatus,
        }),
      });
      setSuccess(
        `Evaluation saved (Overall ${res.overall_score}/10). Student readiness updated to '${res.student_progress.test_readiness}'.`
      );
      setMistakes("");
      setComments("");
      setRecommendation("");
      load();
    } catch (err: any) {
      setError(err.message || "Failed to submit evaluation");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <form onSubmit={submit} className="fg-panel p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#1C2331] pb-3 border-b border-[#E9ECF1]">
          <ClipboardCheck className="w-4 h-4 text-blue-600" /> Record Practical Driving Evaluation (0–10)
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Student</label>
            <select className="fg-select" value={studentId} onChange={(e) => setStudentId(e.target.value)}>
              {students.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.registration_id})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Lesson Date</label>
            <input type="date" className="fg-input" value={lessonDate} onChange={(e) => setLessonDate(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Duration (mins)</label>
            <input type="number" min={15} max={240} className="fg-input" value={duration} onChange={(e) => setDuration(Number(e.target.value))} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Status</label>
            <select className="fg-select" value={completionStatus} onChange={(e) => setCompletionStatus(e.target.value)}>
              <option>Completed</option>
              <option>Needs Follow-up</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 bg-[#F7F9FC] p-4 rounded-md border border-[#E2E7EF]">
          {skills.map((s) => (
            <div key={s.key}>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="truncate">{s.label}</span>
                <span className="text-blue-700 font-bold">{scores[s.key] ?? 7}/10</span>
              </div>
              <input
                type="range"
                min={0}
                max={10}
                step={0.5}
                value={scores[s.key] ?? 7}
                onChange={(e) => setScores((p) => ({ ...p, [s.key]: Number(e.target.value) }))}
                className="w-full accent-blue-600"
              />
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Mistakes Observed</label>
            <textarea className="fg-textarea min-h-[75px]" value={mistakes} onChange={(e) => setMistakes(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Comments</label>
            <textarea className="fg-textarea min-h-[75px]" value={comments} onChange={(e) => setComments(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Next-Session Recommendation</label>
            <textarea className="fg-textarea min-h-[75px]" value={recommendation} onChange={(e) => setRecommendation(e.target.value)} />
          </div>
        </div>

        <button type="submit" disabled={submitting} className="fg-btn-primary">
          {submitting ? "Submitting Evaluation..." : "Submit Evaluation & Notify Student"}
        </button>
      </form>

      <div className="fg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-[#D9DEE6]">
          <h3 className="text-sm font-bold text-[#1C2331]">Submitted Evaluation History</h3>
        </div>
        {history.length === 0 ? (
          <div className="p-5"><EmptyState title="No evaluations submitted" description="Your completed student evaluations appear here." /></div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table fg-table-compact">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Student</th>
                  <th>Score</th>
                  <th>Status</th>
                  <th>Recommendation</th>
                </tr>
              </thead>
              <tbody>
                {history.map((e) => (
                  <tr key={e.id}>
                    <td>{formatDate(e.lesson_date)}</td>
                    <td className="font-bold">{e.student_name}</td>
                    <td className="font-bold text-blue-700">{e.overall_score}/10</td>
                    <td><StatusBadge status={e.lesson_completion_status} /></td>
                    <td className="max-w-md truncate">{e.recommended_improvement || e.comments || "—"}</td>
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
