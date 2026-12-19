"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, Gauge, Lock, Mail, Phone, User as UserIcon } from "lucide-react";
import { getRoleHome, useAuth } from "@/lib/auth";
import { ErrorBanner } from "@/components/States";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(4, "Password is required"),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email address"),
  phone: z.string().min(7, "Enter a valid phone number"),
  password: z.string().min(6, "Password must be at least 6 characters"),
  preferred_language: z.string().default("en"),
});

type LoginValues = z.infer<typeof loginSchema>;
type RegisterValues = z.infer<typeof registerSchema>;

function LoginFormContent() {
  const searchParams = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { login, register: registerAccount } = useAuth();
  const router = useRouter();

  const loginForm = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const registerForm = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { full_name: "", email: "", phone: "", password: "", preferred_language: "en" },
  });

  const onLogin = async (values: LoginValues) => {
    setError("");
    setSubmitting(true);
    try {
      const u = await login(values.email, values.password);
      router.replace(getRoleHome(u.role));
    } catch (e: any) {
      setError(e.message || "Unable to sign in");
    } finally {
      setSubmitting(false);
    }
  };

  const onRegister = async (values: RegisterValues) => {
    setError("");
    setSubmitting(true);
    try {
      await registerAccount(values);
      router.replace("/student/registration");
    } catch (e: any) {
      setError(e.message || "Unable to create account");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (email: string, password: string) => {
    setMode("login");
    setError("");
    loginForm.setValue("email", email);
    loginForm.setValue("password", password);
  };

  return (
    <div className="fg-auth-shell">
      {/* Left BMW-inspired Full-Bleed Automotive Panel */}
      <div className="fg-auth-visual">
        <img
          src="/assets/fleet/fleet-lineup.jpg"
          alt="FirstGear 360 modern training fleet forecourt"
          className="fg-auth-bg"
        />
        <div className="fg-auth-scrim" aria-hidden="true" />

        <div className="fg-auth-content">
          <Link href="/" className="inline-flex items-center gap-2 text-xs font-semibold text-white/80 hover:text-white mb-10">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to FirstGear 360
          </Link>
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded bg-[#F4C900] text-[#17191A] flex items-center justify-center">
              <Gauge className="w-5 h-5" />
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-tight text-white">FirstGear 360</div>
              <div className="text-[10px] uppercase tracking-[0.16em] text-[#F4C900] font-bold">
                One Platform. Every Journey.
              </div>
            </div>
          </div>
          <h1 className="text-3xl lg:text-4xl font-extrabold leading-[1.08] tracking-tight max-w-lg text-white">
            Precision training, connected from first lesson to driving test.
          </h1>
          <p className="text-sm text-white/75 mt-4 leading-relaxed max-w-md">
            Sign in to access your role-scoped Student, Instructor, or Administration workspace.
          </p>
        </div>

        <div className="fg-auth-content mt-10 pt-6 border-t border-white/15">
          <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#F4C900] mb-3">
            Seeded Evaluation Accounts (Click to Autofill)
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
            {[
              { label: "Student", email: "student@firstgear360.com", pass: "Student@123" },
              { label: "Instructor", email: "instructor@firstgear360.com", pass: "Instructor@123" },
              { label: "Admin", email: "admin@firstgear360.com", pass: "Admin@123" },
            ].map((demo) => (
              <button
                key={demo.email}
                type="button"
                onClick={() => fillDemo(demo.email, demo.pass)}
                className="text-left px-3 py-2.5 rounded bg-black/45 hover:bg-black/65 border border-white/15 backdrop-blur-sm transition"
              >
                <div className="font-bold text-white">{demo.label}</div>
                <div className="text-white/65 font-mono text-[10px] truncate">{demo.email}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Right Clean Auth Form Panel */}
      <div className="fg-auth-panel">
        <div className="w-full max-w-md bg-white border border-[#E5E5E2] rounded-md p-8">
          <div className="flex border-b border-[#E5E5E2] mb-6">
            <button
              type="button"
              onClick={() => { setMode("login"); setError(""); }}
              className={`flex-1 pb-3 text-xs font-extrabold uppercase tracking-wider border-b-2 transition ${
                mode === "login" ? "border-[#17191A] text-[#17191A]" : "border-transparent text-[#777777]"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode("register"); setError(""); }}
              className={`flex-1 pb-3 text-xs font-extrabold uppercase tracking-wider border-b-2 transition ${
                mode === "register" ? "border-[#17191A] text-[#17191A]" : "border-transparent text-[#777777]"
              }`}
            >
              Create Account
            </button>
          </div>

          {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

          {mode === "login" ? (
            <form onSubmit={loginForm.handleSubmit(onLogin)} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-[#17191A] mb-1.5">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-[#777777] absolute left-3 top-1/2 -translate-y-1/2" />
                  <input type="email" className="fg-input pl-9" placeholder="you@example.com" {...loginForm.register("email")} />
                </div>
                {loginForm.formState.errors.email && (
                  <p className="text-xs text-rose-600 mt-1">{loginForm.formState.errors.email.message}</p>
                )}
              </div>
              <div>
                <label className="block text-xs font-bold text-[#17191A] mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-[#777777] absolute left-3 top-1/2 -translate-y-1/2" />
                  <input type="password" className="fg-input pl-9" placeholder="••••••••" {...loginForm.register("password")} />
                </div>
                {loginForm.formState.errors.password && (
                  <p className="text-xs text-rose-600 mt-1">{loginForm.formState.errors.password.message}</p>
                )}
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-3 rounded bg-[#F4C900] hover:bg-[#E0B800] text-[#17191A] text-xs font-extrabold uppercase tracking-wider transition disabled:opacity-60"
              >
                {submitting ? "Signing in..." : "Sign In"}
              </button>
            </form>
          ) : (
            <form onSubmit={registerForm.handleSubmit(onRegister)} className="space-y-3.5">
              <div>
                <label className="block text-xs font-bold text-[#17191A] mb-1">Full Name</label>
                <div className="relative">
                  <UserIcon className="w-4 h-4 text-[#777777] absolute left-3 top-1/2 -translate-y-1/2" />
                  <input className="fg-input pl-9" placeholder="Ananya Pillai" {...registerForm.register("full_name")} />
                </div>
              </div>
              <div>
                <label className="block text-xs font-bold text-[#17191A] mb-1">Email</label>
                <input type="email" className="fg-input" placeholder="you@example.com" {...registerForm.register("email")} />
              </div>
              <div>
                <label className="block text-xs font-bold text-[#17191A] mb-1">Phone</label>
                <div className="relative">
                  <Phone className="w-4 h-4 text-[#777777] absolute left-3 top-1/2 -translate-y-1/2" />
                  <input className="fg-input pl-9" placeholder="+91 98765 43210" {...registerForm.register("phone")} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-[#17191A] mb-1">Password</label>
                  <input type="password" className="fg-input" placeholder="Min 6 chars" {...registerForm.register("password")} />
                </div>
                <div>
                  <label className="block text-xs font-bold text-[#17191A] mb-1">Language</label>
                  <select className="fg-select" {...registerForm.register("preferred_language")}>
                    <option value="en">English</option>
                    <option value="ml">Malayalam</option>
                    <option value="hi">Hindi</option>
                  </select>
                </div>
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-3 rounded bg-[#17191A] hover:bg-[#2a2d2f] text-white text-xs font-extrabold uppercase tracking-wider transition disabled:opacity-60"
              >
                {submitting ? "Creating account..." : "Start AI Course Registration"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#FAFAF8]" />}>
      <LoginFormContent />
    </Suspense>
  );
}
