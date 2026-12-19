"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBanner, LoadingGrid, SuccessBanner } from "@/components/States";

export default function StudentProfilePage() {
  const { refreshUser } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [emergencyContact, setEmergencyContact] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    apiFetch("/students/me")
      .then((res) => {
        setProfile(res.student);
        setFullName(res.student.name || "");
        setPhone(res.student.phone || "");
        setAddress(res.student.address || "");
        setEmergencyContact(res.student.emergency_contact || "");
        setPreferredLanguage(res.student.preferred_language || "en");
      })
      .catch((e: any) => setError(e.message || "Failed to load profile"))
      .finally(() => setLoading(false));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const updated = await apiFetch("/students/me", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName,
          phone,
          address,
          emergency_contact: emergencyContact,
          preferred_language: preferredLanguage,
        }),
      });
      setProfile(updated.student);
      await refreshUser();
      setSuccess("Profile saved successfully.");
    } catch (err: any) {
      setError(err.message || "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingGrid rows={2} />;
  return (
    <div className="max-w-2xl space-y-5">
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="fg-panel p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-[#E7E2DA]">
          <div>
            <h2 className="text-lg font-bold text-[#0F223D]">My Profile</h2>
            <p className="text-xs font-mono text-slate-500 mt-0.5">
              Registration ID: {profile?.registration_id}
            </p>
          </div>
          <StatusBadge status={profile?.registration_status} />
        </div>

        <form onSubmit={save} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input className="fg-input" value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email (read-only)</label>
              <input className="fg-input bg-slate-50 text-slate-500" value={profile?.email || ""} disabled />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone Number</label>
              <input className="fg-input" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Emergency Contact</label>
              <input className="fg-input" value={emergencyContact} onChange={(e) => setEmergencyContact(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred Language</label>
              <select className="fg-select" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)}>
                <option value="en">English</option>
                <option value="ml">Malayalam</option>
                <option value="hi">Hindi</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Enrolled Course</label>
              <input className="fg-input bg-slate-50 text-slate-500" value={profile?.course_name || "Pending"} disabled />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Residential Address</label>
            <textarea className="fg-textarea" value={address} onChange={(e) => setAddress(e.target.value)} />
          </div>
          <button type="submit" disabled={saving} className="fg-btn-primary">
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </form>
      </div>
    </div>
  );
}
