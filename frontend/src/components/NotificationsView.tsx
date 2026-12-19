"use client";

import React, { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { EmptyState, ErrorBanner, LoadingTable } from "./States";

interface NotificationItem {
  id: string;
  event_type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export function NotificationsView() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [channels, setChannels] = useState<Record<string, { configured: boolean; status: string }>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await apiFetch("/notifications");
      setItems(data.items || []);
      setUnread(data.unread_count || 0);
      setChannels(data.channels || {});
    } catch (e: any) {
      setError(e.message || "Failed to load notifications");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    await apiFetch(`/notifications/${id}/read`, { method: "PATCH" });
    load();
  };

  const markAllRead = async () => {
    await apiFetch("/notifications/mark-all-read", { method: "PATCH" });
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Notifications Centre</h2>
          <p className="text-xs text-slate-500 mt-0.5">{unread} unread notification(s)</p>
        </div>
        {unread > 0 && (
          <button
            type="button"
            onClick={markAllRead}
            className="fg-btn-secondary inline-flex items-center gap-1.5"
          >
            <CheckCheck className="w-4 h-4" /> Mark all as read
          </button>
        )}
      </div>

      {Object.keys(channels).length > 0 && (
        <div className="fg-panel p-4 flex flex-wrap gap-3 text-xs">
          {Object.entries(channels).map(([key, info]) => (
            <div
              key={key}
              className={`px-3 py-1.5 rounded-md border ${
                info.configured
                  ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                  : "bg-slate-50 border-slate-200 text-slate-600"
              }`}
            >
              <strong className="uppercase mr-1">{key}:</strong>
              {info.status}
            </div>
          ))}
        </div>
      )}

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading ? (
        <div className="fg-panel"><LoadingTable /></div>
      ) : items.length === 0 ? (
        <EmptyState
          title="You're all caught up"
          description="Schedule updates, registration reviews, evaluations, and slot alerts will appear here."
        />
      ) : (
        <div className="fg-panel divide-y divide-slate-100">
          {items.map((n) => (
            <div
              key={n.id}
              className={`p-4 flex items-start justify-between gap-4 ${
                n.is_read ? "bg-white" : "bg-teal-50/40"
              }`}
            >
              <div className="flex items-start gap-3 min-w-0">
                <div
                  className={`mt-0.5 w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                    n.is_read ? "bg-slate-100 text-slate-500" : "bg-teal-100 text-teal-700"
                  }`}
                >
                  <Bell className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h4 className="text-sm font-semibold text-slate-900">{n.title}</h4>
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-teal-600" />}
                  </div>
                  <p className="text-xs text-slate-600 mt-0.5 leading-relaxed">{n.message}</p>
                  <p className="text-[11px] text-slate-400 mt-1">{formatDateTime(n.created_at)}</p>
                </div>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  onClick={() => markRead(n.id)}
                  className="text-xs font-semibold text-teal-700 hover:underline whitespace-nowrap"
                >
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
