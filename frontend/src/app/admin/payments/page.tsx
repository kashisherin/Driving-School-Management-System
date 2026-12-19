"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDateTime } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal } from "@/components/ConfirmModal";
import { ErrorBanner, LoadingTable, SuccessBanner } from "@/components/States";

export default function AdminPaymentsPage() {
  const [data, setData] = useState<any>(null);
  const [target, setTarget] = useState<any>(null);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("UPI / Bank Transfer (Manual)");
  const [ref, setRef] = useState("");
  const [type, setType] = useState("Payment");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      setData(await apiFetch("/payments"));
    } catch (e: any) {
      setError(e.message || "Failed to load payments");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const record = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target) return;
    setError("");
    setSuccess("");
    try {
      const res = await apiFetch("/payments/record", {
        method: "POST",
        body: JSON.stringify({
          invoice_id: target.id,
          amount: Number(amount),
          payment_method: method,
          transaction_reference: ref || null,
          payment_type: type,
        }),
      });
      setTarget(null);
      setAmount("");
      setRef("");
      setSuccess(`Recorded ${res.receipt_number}. Invoice status: ${res.invoice_status}.`);
      load();
    } catch (err: any) {
      setError(err.message || "Failed to record payment");
    }
  };

  return (
    <div className="space-y-5">
      {error && <ErrorBanner message={error} onRetry={load} />}
      {success && <SuccessBanner message={success} />}

      {data && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3.5">
          <div className="admin-kpi-tile">
            <span className="admin-kpi-label">Total Billed</span>
            <span className="admin-kpi-value text-xl">{formatCurrency(data.summary.total_billed)}</span>
          </div>
          <div className="admin-kpi-tile">
            <span className="admin-kpi-label">Collected</span>
            <span className="admin-kpi-value text-xl text-emerald-700">{formatCurrency(data.summary.total_collected)}</span>
          </div>
          <div className="admin-kpi-tile">
            <span className="admin-kpi-label">Outstanding</span>
            <span className="admin-kpi-value text-xl text-rose-700">{formatCurrency(data.summary.outstanding)}</span>
          </div>
          <div className="admin-kpi-tile">
            <span className="admin-kpi-label">Payment Provider</span>
            <span className="text-sm font-bold text-slate-900 mt-1 uppercase">{data.provider}</span>
            <span className="text-[11px] text-slate-500">Manual recording active</span>
          </div>
        </div>
      )}

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-[#0B1628]">Invoices</h3>
        </div>
        {loading ? (
          <LoadingTable />
        ) : (
          <div className="fg-table-wrap">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Invoice #</th>
                  <th>Student</th>
                  <th>Description</th>
                  <th>Total</th>
                  <th>Paid</th>
                  <th>Balance</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {(data?.invoices || []).map((i: any) => (
                  <tr key={i.id}>
                    <td className="font-mono text-xs font-bold">{i.invoice_number}</td>
                    <td className="font-bold">{i.student_name}</td>
                    <td>{i.description}</td>
                    <td>{formatCurrency(i.total_amount)}</td>
                    <td className="text-emerald-700 font-semibold">{formatCurrency(i.paid_amount)}</td>
                    <td className="font-bold">{formatCurrency(i.balance)}</td>
                    <td><StatusBadge status={i.status} /></td>
                    <td>
                      <button
                        type="button"
                        onClick={() => {
                          setTarget(i);
                          setAmount(String(i.balance > 0 ? i.balance : ""));
                          setType("Payment");
                        }}
                        className="text-xs font-bold text-teal-700 hover:underline"
                      >
                        Record Entry
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="fg-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-[#0B1628]">Transaction History & Receipts</h3>
        </div>
        <div className="fg-table-wrap">
          <table className="fg-table">
            <thead>
              <tr>
                <th>Receipt #</th>
                <th>Student</th>
                <th>Type</th>
                <th>Amount</th>
                <th>Method</th>
                <th>Reference</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {(data?.payments || []).map((p: any) => (
                <tr key={p.id}>
                  <td className="font-mono text-xs font-bold">{p.receipt_number}</td>
                  <td>{p.student_name}</td>
                  <td><StatusBadge status={p.payment_type === "Refund" ? "Rejected" : "Completed"} /></td>
                  <td className="font-bold">{formatCurrency(p.amount)}</td>
                  <td>{p.payment_method}</td>
                  <td className="font-mono text-xs">{p.transaction_reference || "—"}</td>
                  <td className="text-xs text-slate-500">{formatDateTime(p.paid_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={!!target} title={`Manual Entry · ${target?.invoice_number || ""}`} onClose={() => setTarget(null)}>
        <form onSubmit={record} className="space-y-3">
          <select className="fg-select" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="Payment">Payment</option>
            <option value="Refund">Refund</option>
          </select>
          <input type="number" step="0.01" className="fg-input" placeholder="Amount (INR)" value={amount} onChange={(e) => setAmount(e.target.value)} required />
          <input className="fg-input" placeholder="Method" value={method} onChange={(e) => setMethod(e.target.value)} />
          <input className="fg-input" placeholder="Reference / Receipt Ref" value={ref} onChange={(e) => setRef(e.target.value)} />
          <button type="submit" className="w-full fg-btn-primary">Confirm Entry</button>
        </form>
      </Modal>
    </div>
  );
}
