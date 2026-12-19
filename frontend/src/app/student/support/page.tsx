"use client";

import React from "react";
import Link from "next/link";
import { Clock, HelpCircle, Mail, MapPin, Phone } from "lucide-react";

export default function StudentSupportPage() {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="fg-panel p-6">
        <h2 className="text-lg font-bold text-[#0F223D] flex items-center gap-2">
          <HelpCircle className="w-5 h-5 text-teal-700" /> Help & Support
        </h2>
        <p className="text-xs text-slate-600 mt-1">
          Reach the FirstGear Driving School administration desk for scheduling, documentation,
          accessible training, or test preparation questions.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5 text-sm">
          <div className="fg-panel-muted p-4 flex items-start gap-3">
            <Phone className="w-4 h-4 text-teal-700 mt-0.5" />
            <div>
              <div className="font-bold text-[#0F223D]">Support Desk</div>
              <div className="text-xs text-slate-600 mt-0.5">+91 98470 10001 (Office Desk)</div>
            </div>
          </div>
          <div className="fg-panel-muted p-4 flex items-start gap-3">
            <Mail className="w-4 h-4 text-teal-700 mt-0.5" />
            <div>
              <div className="font-bold text-[#0F223D]">Email</div>
              <div className="text-xs text-slate-600 mt-0.5">support@firstgear360.com</div>
            </div>
          </div>
          <div className="fg-panel-muted p-4 flex items-start gap-3">
            <Clock className="w-4 h-4 text-teal-700 mt-0.5" />
            <div>
              <div className="font-bold text-[#0F223D]">Training & Office Hours</div>
              <div className="text-xs text-slate-600 mt-0.5">Mon – Sat: 06:30 AM – 07:30 PM</div>
            </div>
          </div>
          <div className="fg-panel-muted p-4 flex items-start gap-3">
            <MapPin className="w-4 h-4 text-teal-700 mt-0.5" />
            <div>
              <div className="font-bold text-[#0F223D]">Main Training Centre</div>
              <div className="text-xs text-slate-600 mt-0.5">Kakkanad, Ernakulam, Kerala</div>
            </div>
          </div>
        </div>
      </div>

      <div className="fg-panel p-6 space-y-4">
        <h3 className="text-sm font-bold text-[#0F223D]">Frequently Asked Questions</h3>
        {[
          {
            q: "How does slot release work when I take leave?",
            a: "Once administration approves your leave request, your training slot is marked Available and eligible students are notified. The first successful booking confirms atomically.",
          },
          {
            q: "Who approves my registration and test date?",
            a: "The AI registration assistant collects verified information and submits it to our database. Official approvals, instructor allocation, and RTO test dates are confirmed by the administrator.",
          },
          {
            q: "Can I request an adapted vehicle or extra support?",
            a: "Yes — visit the Special Care portal to request hand-operated controls, pedal extensions, cushions, or accessible automatic vehicles.",
          },
        ].map((f) => (
          <div key={f.q} className="border-b border-[#E7E2DA] last:border-0 pb-3 last:pb-0">
            <div className="text-sm font-semibold text-[#0F223D]">{f.q}</div>
            <p className="text-xs text-slate-600 mt-1 leading-relaxed">{f.a}</p>
          </div>
        ))}
        <div className="pt-2">
          <Link href="/student/registration" className="fg-btn-primary inline-flex items-center">
            Open AI Registration Assistant
          </Link>
        </div>
      </div>
    </div>
  );
}
