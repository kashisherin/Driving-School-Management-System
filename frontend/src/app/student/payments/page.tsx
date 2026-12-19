"use client";

import React, { useEffect, useState } from "react";
import { CreditCard, Info } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDate, formatDateTime } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBanner, LoadingGrid } from "@/components/States";

export default function StudentPaymentsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch("/students/me/payments");
      setData(res);
    } catch (e: any) {
      setError(e.message || "Failed to load payment records");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingGrid rows={3} />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const { summary, invoices, payments } = data;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="fg-panel p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">Total Course Fees</div>
          <div className="text-2xl font-extrabold text-[#0F223D] mt-1">
            {formatCurrency(summary.total_fees, summary.currency)}
          </div>
        </div>
        <div className="fg-panel p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">Amount Paid</div>
          <div className="text-2xl font-extrabold text-emerald-700 mt-1">
            {formatCurrency(summary.amount_paid, summary.currency)}
          </div>
        </div>
        <div className="fg-panel p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">Outstanding Balance</div>
          <div className="text-2xl font-extrabold text-[#0F223D] mt-1">
            {formatCurrency(summary.outstanding_balance, summary.currency)}
          </div>
        </div>
      </div>

      <div className="fg-panel p-4 bg-blue-50/70 border-blue-200 flex items-start gap-2.5 text-xs text-blue-900">
        <Info className="w-4 h-4 flex-shrink-0 mt-0.5" />
        <span>
          <strong>Payment mode:</strong> Manual payment recording is active. No raw card details
          are collected or stored on this platform. Online payments activate once a payment gateway
          (e.g., Razorpay) is configured in environment variables.
        </span>
      </div>

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-[#E7E2DA] flex items-center gap-2">
          <CreditCard className="w-4 h-4 text-teal-700" />
          <h3 className="text-sm font-bold text-[#0F223D]">Invoices</h3>
        </div>
        {invoices.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No invoices issued" description="Invoices appear automatically when a course registration is submitted." />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Invoice #</th>
                  <th>Description</th>
                  <th>Total</th>
                  <th>Paid</th>
                  <th>Balance</th>
                  <th>Due Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {invoices.map((i: any) => (
                  <tr key={i.id}>
                    <td className="font-mono font-bold">{i.invoice_number}</td>
                    <td>{i.description}</td>
                    <td>{formatCurrency(i.total_amount)}</td>
                    <td className="text-emerald-700 font-semibold">{formatCurrency(i.paid_amount)}</td>
                    <td className="font-bold">{formatCurrency(i.balance)}</td>
                    <td>{formatDate(i.due_date)}</td>
                    <td><StatusBadge status={i.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-[#E7E2DA]">
          <h3 className="text-sm font-bold text-[#0F223D]">Payment Receipts</h3>
        </div>
        {payments.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No receipts recorded" description="Verified payments recorded by administration will appear here." />
          </div>
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Receipt #</th>
                  <th>Type</th>
                  <th>Amount</th>
                  <th>Method</th>
                  <th>Reference</th>
                  <th>Paid At</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {payments.map((p: any) => (
                  <tr key={p.id}>
                    <td className="font-mono font-bold">{p.receipt_number}</td>
                    <td>{p.payment_type}</td>
                    <td className="font-bold">{formatCurrency(p.amount)}</td>
                    <td>{p.payment_method}</td>
                    <td className="font-mono text-xs">{p.transaction_reference || "—"}</td>
                    <td>{formatDateTime(p.paid_at)}</td>
                    <td><StatusBadge status={p.status} /></td>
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
