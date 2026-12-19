"use client";

import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  Bot,
  FileText,
  Globe,
  Paperclip,
  RotateCcw,
  Send,
  User as UserIcon,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBanner, SuccessBanner } from "@/components/States";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  provider?: string;
  cards?: any[];
}

const WELCOME_CHIPS = [
  "Apply for a driving licence",
  "View available courses",
  "Check course fees",
  "Ask about registration",
  "Talk to support",
];

export default function StudentRegistrationChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "Hey! Welcome to FirstGear Driving School. How can I help you today?",
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    },
  ]);
  const [chips, setChips] = useState<string[]>(WELCOME_CHIPS);
  const [input, setInput] = useState("");
  const [language, setLanguage] = useState("en");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [progress, setProgress] = useState(10);
  const [step, setStep] = useState("welcome");
  const [typing, setTyping] = useState(false);
  const [aiHealth, setAiHealth] = useState<any>(null);
  const [myRegistrations, setMyRegistrations] = useState<any[]>([]);
  const [activeRegId, setActiveRegId] = useState<string | null>(null);
  const [docType, setDocType] = useState("Identity Proof");
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadMeta = async () => {
    try {
      const [h, regs] = await Promise.all([
        apiFetch("/ai/health"),
        apiFetch("/registrations/me"),
      ]);
      setAiHealth(h);
      setMyRegistrations(regs.items || []);
      if (regs.items?.length) setActiveRegId(regs.items[0].id);
    } catch {
      // non-fatal
    }
  };

  useEffect(() => {
    loadMeta();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, typing]);

  const sendMessage = async (textToSend?: string) => {
    const text = (textToSend ?? input).trim();
    if (!text || typing) return;
    setError("");
    setStatusMsg("");
    if (!textToSend) setInput("");

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setTyping(true);

    try {
      const res = await apiFetch("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: text,
          conversation_id: conversationId,
          language,
          agent_type: "registration",
        }),
      });
      setConversationId(res.conversation_id);
      setProgress(res.progress_percent || 10);
      setStep(res.current_step || "welcome");
      setChips(res.suggested_replies || []);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id || `a-${Date.now()}`,
          role: "assistant",
          content: res.reply,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
          provider: res.provider,
          cards: res.cards || [],
        },
      ]);
      if (res.registration?.id) {
        setActiveRegId(res.registration.id);
        setStatusMsg(`Registration ${res.registration.registration_number} saved to database.`);
        loadMeta();
      }
    } catch (e: any) {
      setError(e.message || "AI assistant request failed. Please try again.");
    } finally {
      setTyping(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!activeRegId) {
      setError("Submit a registration first before attaching documents, or complete the chat steps.");
      e.target.value = "";
      return;
    }
    setError("");
    const fd = new FormData();
    fd.append("document_type", docType);
    fd.append("file", file);
    try {
      await apiFetch(`/registrations/${activeRegId}/documents`, {
        method: "POST",
        body: fd,
      });
      setStatusMsg(`Uploaded ${file.name} (${docType}) securely.`);
      loadMeta();
    } catch (err: any) {
      setError(err.message || "Document upload failed");
    } finally {
      e.target.value = "";
    }
  };

  const resetChat = () => {
    setConversationId(null);
    setProgress(10);
    setStep("welcome");
    setChips(WELCOME_CHIPS);
    setMessages([
      {
        id: "welcome-reset",
        role: "assistant",
        content: "Hey! Welcome to FirstGear Driving School. How can I help you today?",
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      },
    ]);
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
      {/* Main Chat Window */}
      <div className="xl:col-span-8 space-y-3">
        {error && <ErrorBanner message={error} />}
        {statusMsg && <SuccessBanner message={statusMsg} />}

        <div className="chat-shell">
          <div className="chat-header">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-teal-500 text-white flex items-center justify-center">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <div className="text-sm font-bold leading-tight">FirstGear Registration Assistant</div>
                <div className="text-[11px] text-teal-200">
                  {aiHealth?.mode === "ollama"
                    ? `Ollama Active · ${aiHealth.active_model}`
                    : "Verified Guided Engine (Ollama offline)"}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <div className="flex items-center gap-1.5 bg-white/10 rounded-md px-2 py-1 text-xs">
                <Globe className="w-3.5 h-3.5 text-teal-300" />
                <select
                  aria-label="Preferred language"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="bg-transparent text-white text-xs focus:outline-none"
                >
                  <option value="en" className="text-slate-900">English</option>
                  <option value="ml" className="text-slate-900">Malayalam</option>
                  <option value="hi" className="text-slate-900">Hindi</option>
                </select>
              </div>
              <button
                type="button"
                onClick={resetChat}
                className="p-2 rounded-md bg-white/10 hover:bg-white/20 text-white transition"
                title="Restart conversation"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="px-5 py-2.5 bg-[#FAF8F5] border-b border-[#E7E2DA] flex items-center justify-between gap-4">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Registration Step: <span className="text-[#0F223D]">{step.replace(/_/g, " ")}</span>
            </span>
            <div className="flex items-center gap-2 w-48">
              <div className="student-progress-track flex-1">
                <motion.div
                  animate={{ width: `${progress}%` }}
                  className="student-progress-fill"
                />
              </div>
              <span className="text-[11px] font-bold text-teal-700">{progress}%</span>
            </div>
          </div>

          {/* Messages */}
          <div className="chat-messages">
            {messages.map((m) => (
              <motion.div
                key={m.id}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
              >
                <div className={`flex items-end gap-2 ${m.role === "user" ? "flex-row-reverse" : ""}`}>
                  <div
                    className={`w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 ${
                      m.role === "user"
                        ? "bg-[#0F223D] text-white"
                        : "bg-teal-100 text-teal-800"
                    }`}
                  >
                    {m.role === "user" ? <UserIcon className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
                  </div>
                  <div className={m.role === "user" ? "chat-bubble-user" : "chat-bubble-assistant"}>
                    {m.content}
                  </div>
                </div>

                {/* Verified Course Cards */}
                {m.cards && m.cards.length > 0 && (
                  <div className="mt-2.5 ml-9 grid grid-cols-1 md:grid-cols-2 gap-2.5 max-w-[85%]">
                    {m.cards.map((c: any) => (
                      <div
                        key={c.id || c.code}
                        className="border border-[#E7E2DA] bg-white rounded-lg p-3.5 shadow-sm flex flex-col justify-between"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-teal-50 text-teal-800">
                              {c.licence_category}
                            </span>
                            <span className="text-xs font-extrabold text-[#0F223D]">
                              {formatCurrency(c.total_fee)}
                            </span>
                          </div>
                          <div className="text-sm font-bold text-[#0F223D] mt-1.5">{c.name}</div>
                          <div className="text-[11px] text-slate-500 mt-1">
                            {c.total_sessions} sessions · {c.duration_days} days
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => sendMessage(c.name)}
                          className="mt-2.5 text-xs font-bold text-teal-700 hover:underline text-left"
                        >
                          Select this course →
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                <span className="text-[10px] text-slate-400 mt-1 px-9">
                  {m.timestamp}
                  {m.provider && m.role === "assistant" && m.provider !== "system"
                    ? ` · ${m.provider}`
                    : ""}
                </span>
              </motion.div>
            ))}

            {typing && (
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-full bg-teal-100 text-teal-800 flex items-center justify-center">
                  <Bot className="w-3.5 h-3.5" />
                </div>
                <div className="chat-bubble-assistant flex items-center gap-1.5 py-3 px-4">
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Suggested Chips */}
          {chips.length > 0 && (
            <div className="px-4 py-2.5 bg-white border-t border-[#F4F1EC] flex flex-wrap gap-2">
              {chips.map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => sendMessage(chip)}
                  className="chat-chip"
                >
                  {chip}
                </button>
              ))}
            </div>
          )}

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="chat-input-bar"
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.jpg,.jpeg,.png,.webp"
              className="hidden"
              onChange={handleUpload}
            />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              title="Attach supporting document"
              className="p-2.5 rounded-lg border border-[#E7E2DA] text-slate-600 hover:bg-[#FAF8F5]"
            >
              <Paperclip className="w-4 h-4" />
            </button>
            <input
              className="fg-input flex-1"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your message or choose an option above..."
              disabled={typing}
            />
            <button
              type="submit"
              disabled={typing || !input.trim()}
              className="fg-btn-primary inline-flex items-center gap-1.5 disabled:opacity-50"
            >
              <Send className="w-4 h-4" /> Send
            </button>
          </form>
        </div>
      </div>

      {/* Right Column: Visual Course Categories + Document Upload */}
      <div className="xl:col-span-4 space-y-4">
        <div className="fg-card p-5 space-y-3">
          <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#777777]">
            Quick Visual Category Select
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            {[
              { label: "Scooter", send: "Two-wheeler without gear", img: "/assets/courses/scooter.jpg" },
              { label: "Motorcycle", send: "Two-wheeler with gear", img: "/assets/courses/motorcycle.jpg" },
              { label: "Car (LMV)", send: "Light Motor Vehicle", img: "/assets/courses/car-cockpit.jpg", flip: true },
              { label: "Heavy Vehicle", send: "Transport / Heavy Vehicle", img: "/assets/courses/heavy-vehicle.jpg" },
            ].map((cat) => (
              <button
                key={cat.label}
                type="button"
                onClick={() => sendMessage(cat.send)}
                className="group text-left border border-[#E5E5E2] rounded overflow-hidden bg-white hover:border-[#17191A] transition"
              >
                <div className="fg-media-frame h-20">
                  <img src={cat.img} alt={cat.label} className={cat.flip ? "scale-x-[-1]" : undefined} />
                </div>
                <div className="px-2.5 py-1.5 text-[11px] font-bold text-[#17191A] group-hover:text-[#103E32]">
                  {cat.label}
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="fg-panel p-5 space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500">
            <FileText className="w-4 h-4 text-teal-700" /> Document Upload
          </div>
          <p className="text-xs text-slate-600">
            Accepted: PDF, JPG, PNG, WEBP (max 5 MB). Stored securely outside public paths.
          </p>
          <select
            className="fg-select"
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
          >
            <option>Identity Proof</option>
            <option>Address Proof</option>
            <option>Passport Photograph</option>
            <option>Medical Self-Declaration</option>
          </select>
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="w-full fg-btn-secondary inline-flex items-center justify-center gap-2"
          >
            <Paperclip className="w-4 h-4" /> Upload Document
          </button>
        </div>

        <div className="fg-panel p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#0F223D]">My Registration History</h3>
          {myRegistrations.length === 0 ? (
            <p className="text-xs text-slate-500">No registrations submitted yet.</p>
          ) : (
            <div className="space-y-3">
              {myRegistrations.map((r) => (
                <div
                  key={r.id}
                  onClick={() => setActiveRegId(r.id)}
                  className={`p-3.5 rounded-lg border cursor-pointer transition ${
                    activeRegId === r.id
                      ? "border-teal-600 bg-teal-50/40"
                      : "border-[#E7E2DA] bg-[#FAF8F5]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono font-bold text-[#0F223D]">
                      {r.registration_number}
                    </span>
                    <StatusBadge status={r.status} />
                  </div>
                  <div className="text-xs font-semibold text-slate-800 mt-1">
                    {r.course_name}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1 flex justify-between">
                    <span>Fee: {formatCurrency(r.total_fee)}</span>
                    <span>Docs: {r.documents?.length || 0}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
