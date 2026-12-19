"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, SuccessBanner } from "@/components/States";

export default function InstructorProfilePage() {
  const { refreshUser } = useAuth();
  const [info, setInfo] = useState<any>(null);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    apiFetch("/instructors/me")
      .then((res) => {
        setInfo(res.instructor);
        setName(res.instructor.name || "");
        setPhone(res.instructor.phone || "");
      })
      .catch((e: any) => setError(e.message || "Failed to load profile"));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await apiFetch("/instructors/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: name, phone }),
      });
      await refreshUser();
      setSuccess("Instructor profile updated.");
    } catch (err: any) {
      setError(err.message || "Update failed");
    }
  };

  return (
    <div className="max-w-2xl space-y-4">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}
      <div className="fg-panel p-6 space-y-4">
        <div className="pb-3 border-b border-slate-200">
          <h2 className="text-lg font-bold text-[#1C2331]">Instructor Profile</h2>
          <p className="text-xs font-mono text-slate-500">
            {info?.instructor_code} · Licence {info?.licence_number}
          </p>
        </div>
        <form onSubmit={save} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input className="fg-input" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
              <input className="fg-input" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Experience</label>
              <input className="fg-input bg-slate-50" value={`${info?.experience_years ?? 0} years`} disabled />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Specializations</label>
              <input className="fg-input bg-slate-50" value={info?.specializations || "—"} disabled />
            </div>
          </div>
          <button type="submit" className="fg-btn-primary">Save Changes</button>
        </form>
      </div>
    </div>
  );
}
