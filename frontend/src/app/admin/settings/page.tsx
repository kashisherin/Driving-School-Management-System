"use client";

import React, { useEffect, useState } from "react";
import { Bot, Database, Shield } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBanner, LoadingGrid } from "@/components/States";

export default function AdminSettingsPage() {
  const [settings, setSettings] = useState<any>(null);
  const [aiHealth, setAiHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([apiFetch("/admin/settings"), apiFetch("/ai/health")])
      .then(([s, ai]) => {
        setSettings(s);
        setAiHealth(ai);
      })
      .catch((e: any) => setError(e.message || "Failed to load settings"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingGrid rows={3} />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="fg-panel p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-[#0B1628]">
          <Database className="w-4 h-4 text-teal-700" /> Platform Configuration
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div className="p-3 bg-slate-50 rounded border">Application: <strong>{settings?.app_name}</strong></div>
          <div className="p-3 bg-slate-50 rounded border">Environment: <strong>{settings?.environment}</strong></div>
          <div className="p-3 bg-slate-50 rounded border">Database Engine: <strong>{settings?.database_engine}</strong></div>
          <div className="p-3 bg-slate-50 rounded border">Max Students / Instructor: <strong>{settings?.max_students_per_instructor}</strong></div>
          <div className="p-3 bg-slate-50 rounded border">Currency: <strong>{settings?.default_currency}</strong></div>
          <div className="p-3 bg-slate-50 rounded border">Payment Provider: <strong className="uppercase">{settings?.payment_provider}</strong></div>
        </div>
      </div>

      <div className="fg-panel p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-bold text-[#0B1628]">
            <Bot className="w-4 h-4 text-teal-700" /> Local Ollama AI Service
          </div>
          <StatusBadge status={aiHealth?.mode === "ollama" ? "Active" : "Pending"} />
        </div>
        <div className="text-xs text-slate-600 space-y-1">
          <div>Endpoint: <span className="font-mono">{aiHealth?.base_url}</span></div>
          <div>Configured Model: <span className="font-mono">{aiHealth?.configured_model}</span> (fallback: <span className="font-mono">{aiHealth?.fallback_model}</span>)</div>
          <div>Active Mode: <strong>{aiHealth?.mode}</strong></div>
          <div className="p-2.5 bg-slate-50 border rounded mt-2">{aiHealth?.message}</div>
        </div>
      </div>

      <div className="fg-panel p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-[#0B1628]">
          <Shield className="w-4 h-4 text-teal-700" /> Notification Channels
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          {Object.entries(settings?.notification_channels || {}).map(([k, info]: [string, any]) => (
            <div key={k} className="p-3 rounded border flex items-center justify-between">
              <span className="font-bold uppercase">{k}</span>
              <span className={info.configured ? "text-emerald-700 font-semibold" : "text-slate-500"}>
                {info.status}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
