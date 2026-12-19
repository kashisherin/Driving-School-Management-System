"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import {
  Bell,
  ChevronLeft,
  ChevronRight,
  Gauge,
  HelpCircle,
  LogOut,
  Menu,
  Search,
  Settings,
  X,
} from "lucide-react";
import { useAuth, getRoleHome } from "@/lib/auth";
import { initials } from "@/lib/format";
import { apiFetch } from "@/lib/api";

export interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: number;
}

interface TopNavLink {
  label: string;
  href: string;
}

const ROLE_TOP_LINKS: Record<"STUDENT" | "INSTRUCTOR" | "ADMIN", TopNavLink[]> = {
  STUDENT: [
    { label: "Overview", href: "/student/dashboard" },
    { label: "My Course", href: "/student/registration" },
    { label: "Schedule", href: "/student/schedule" },
    { label: "Progress", href: "/student/progress" },
    { label: "Notifications", href: "/student/notifications" },
  ],
  INSTRUCTOR: [
    { label: "Overview", href: "/instructor/dashboard" },
    { label: "Students", href: "/instructor/students" },
    { label: "Schedule", href: "/instructor/schedule" },
    { label: "Evaluations", href: "/instructor/evaluations" },
    { label: "Reports", href: "/instructor/vehicles" },
  ],
  ADMIN: [
    { label: "Overview", href: "/admin/dashboard" },
    { label: "Operations", href: "/admin/registrations" },
    { label: "Fleet", href: "/admin/vehicles" },
    { label: "Finance", href: "/admin/payments" },
    { label: "Reports", href: "/admin/reports" },
  ],
};

const SIDEBAR_PREVIEW: Record<
  "student" | "instructor" | "admin",
  { img: string; label: string; sub: string; href: string }
> = {
  student: {
    img: "/assets/courses/car-cockpit.jpg",
    label: "Active Training Track",
    sub: "Open your course & progress",
    href: "/student/progress",
  },
  instructor: {
    img: "/assets/driving/test-prep.jpg",
    label: "Assigned Training Vehicle",
    sub: "View vehicle & defect logs",
    href: "/instructor/vehicles",
  },
  admin: {
    img: "/assets/fleet/fleet-lineup.jpg",
    label: "Academy Fleet Preview",
    sub: "Open vehicle discovery",
    href: "/admin/vehicles",
  },
};

interface PortalShellProps {
  portal: "student" | "instructor" | "admin";
  allowedRole: "STUDENT" | "INSTRUCTOR" | "ADMIN";
  title: string;
  navItems: NavItem[];
  children: React.ReactNode;
}

export function PortalShell({
  portal,
  allowedRole,
  title,
  navItems,
  children,
}: PortalShellProps) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && user.role !== allowedRole) {
      router.replace(getRoleHome(user.role));
    }
  }, [user, loading, allowedRole, router]);

  useEffect(() => {
    if (!user || user.role !== allowedRole) return;
    apiFetch<{ unread_count: number }>("/notifications")
      .then((res) => setUnreadCount(res.unread_count || 0))
      .catch(() => {});
  }, [user, allowedRole, pathname]);

  if (loading || !user || user.role !== allowedRole) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#FAFAF8]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 rounded bg-[#17191A] flex items-center justify-center text-[#F4C900]">
            <Gauge className="w-5 h-5 animate-pulse" />
          </div>
          <p className="text-sm font-semibold text-[#17191A]">Loading FirstGear 360...</p>
        </div>
      </div>
    );
  }

  const sidebarVariant =
    portal === "student"
      ? "fg-ctx-sidebar-student"
      : portal === "instructor"
      ? "fg-ctx-sidebar-instructor"
      : "fg-ctx-sidebar-admin";

  const portalLabel =
    portal === "student"
      ? "Student Portal"
      : portal === "instructor"
      ? "Instructor Workspace"
      : "Admin Console";

  const topLinks = ROLE_TOP_LINKS[allowedRole];
  const preview = SIDEBAR_PREVIEW[portal];
  const notificationHref = `/${portal}/notifications`;
  const helpHref = portal === "student" ? "/student/support" : `/${portal}/notifications`;
  const settingsHref = portal === "admin" ? "/admin/settings" : `/${portal}/profile`;

  return (
    <div className={`fg-hybrid-shell portal-${portal}`}>
      {/* A. HORIZONTAL CONTEXTUAL TOP TASKBAR */}
      <header className="fg-topbar">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
            className="lg:hidden p-2 rounded border border-[#E5E5E2] text-[#17191A] hover:bg-[#FAFAF8]"
          >
            <Menu className="w-4 h-4" />
          </button>

          <Link href="/" className="fg-brand" title="Back to FirstGear 360 homepage">
            <span className="fg-brand-mark">
              <Gauge className="w-4 h-4" />
            </span>
            <span className="fg-brand-wordmark hidden sm:inline">
              FirstGear <span>360</span>
            </span>
          </Link>

          <span className="hidden xl:inline-block text-[11px] font-bold uppercase tracking-widest text-[#777777] border-l border-[#E5E5E2] pl-3 ml-1">
            {portalLabel}
          </span>
        </div>

        <nav className="fg-topbar-center" aria-label="Role contextual navigation">
          {topLinks.map((lnk) => {
            const active =
              pathname === lnk.href ||
              (lnk.href !== `/${portal}/dashboard` && pathname.startsWith(lnk.href));
            return (
              <Link
                key={lnk.href}
                href={lnk.href}
                className={`fg-topbar-link ${active ? "fg-topbar-link-active" : ""}`}
              >
                {lnk.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-1.5 sm:gap-2">
          <Link
            href={portal === "admin" ? "/admin/students" : "/courses"}
            className="p-2 rounded text-[#444749] hover:text-[#17191A] hover:bg-[#F3F3F0] transition"
            aria-label="Search or browse courses"
            title={portal === "admin" ? "Search students" : "Browse courses"}
          >
            <Search className="w-4 h-4" />
          </Link>
          <Link
            href={notificationHref}
            className="relative p-2 rounded text-[#444749] hover:text-[#17191A] hover:bg-[#F3F3F0] transition"
            aria-label="Notifications"
          >
            <Bell className="w-4 h-4" />
            {unreadCount > 0 && (
              <span className="absolute top-1 right-1 min-w-[16px] h-[16px] px-1 rounded-full bg-[#103E32] text-[#F4C900] text-[9px] font-extrabold flex items-center justify-center">
                {unreadCount}
              </span>
            )}
          </Link>
          <Link
            href={helpHref}
            className="hidden sm:inline-flex p-2 rounded text-[#444749] hover:text-[#17191A] hover:bg-[#F3F3F0] transition"
            aria-label="Help"
          >
            <HelpCircle className="w-4 h-4" />
          </Link>
          <Link
            href={settingsHref}
            className="hidden sm:inline-flex p-2 rounded text-[#444749] hover:text-[#17191A] hover:bg-[#F3F3F0] transition"
            aria-label="Settings or Profile"
          >
            <Settings className="w-4 h-4" />
          </Link>
          <div className="flex items-center gap-2 pl-2 ml-1 border-l border-[#E5E5E2]">
            <div className="w-8 h-8 rounded-full bg-[#17191A] text-[#F4C900] text-[11px] font-extrabold flex items-center justify-center">
              {initials(user.full_name)}
            </div>
            <div className="hidden md:block leading-tight">
              <div className="text-xs font-bold text-[#17191A] max-w-[130px] truncate">
                {user.full_name}
              </div>
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#777777]">
                {user.role}
              </div>
            </div>
          </div>
        </div>
      </header>

      <div className="fg-hybrid-body">
        {/* B. CONTEXTUAL COLLAPSIBLE SIDEBAR */}
        <motion.aside
          animate={{ width: collapsed ? 76 : 264 }}
          transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
          className={`fg-ctx-sidebar ${sidebarVariant} hidden lg:flex`}
        >
          <div className="px-3 pt-3 pb-2 flex items-center justify-between border-b border-white/10">
            {!collapsed && (
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-white/50 px-2">
                {title}
              </span>
            )}
            <button
              type="button"
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className={`w-7 h-7 rounded flex items-center justify-center text-white/70 hover:bg-white/10 hover:text-white transition ${
                collapsed ? "mx-auto" : ""
              }`}
            >
              {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            </button>
          </div>

          {!collapsed && (
            <Link href={preview.href} className="fg-sidebar-preview block group">
              <img src={preview.img} alt={preview.label} />
              <div className="fg-sidebar-preview-cap">
                <div className="font-bold text-white group-hover:text-[#F4C900] transition">
                  {preview.label}
                </div>
                <div className="text-[10px] text-white/60">{preview.sub}</div>
              </div>
            </Link>
          )}

          <nav className="flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-0.5" aria-label="Sidebar navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active =
                pathname === item.href ||
                (item.href !== `/${portal}/dashboard` && pathname.startsWith(item.href));
              const badge = item.href === notificationHref ? unreadCount : item.badge;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`fg-nav-link ${active ? "fg-nav-link-active" : ""} ${
                    collapsed ? "justify-center px-0" : ""
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId={`active-sidebar-${portal}`}
                      className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r bg-[#F4C900]"
                    />
                  )}
                  <Icon className="w-[17px] h-[17px] flex-shrink-0" />
                  {!collapsed && <span className="flex-1 truncate">{item.label}</span>}
                  {!collapsed && badge && badge > 0 ? (
                    <span className="px-1.5 py-0.5 text-[10px] font-extrabold rounded-full bg-[#F4C900] text-[#17191A]">
                      {badge}
                    </span>
                  ) : null}
                  {collapsed && <span className="fg-nav-tooltip">{item.label}</span>}
                </Link>
              );
            })}
          </nav>

          <div className="p-3 border-t border-white/10">
            <button
              type="button"
              onClick={logout}
              className={`w-full fg-nav-link text-white/70 hover:text-rose-300 hover:bg-rose-500/10 ${
                collapsed ? "justify-center px-0" : ""
              }`}
            >
              <LogOut className="w-4 h-4 flex-shrink-0" />
              {!collapsed && <span>Sign Out</span>}
              {collapsed && <span className="fg-nav-tooltip">Sign Out</span>}
            </button>
          </div>
        </motion.aside>

        {/* Mobile Drawer */}
        <AnimatePresence>
          {mobileOpen && (
            <div className="fixed inset-0 z-50 lg:hidden flex">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                onClick={() => setMobileOpen(false)}
                className="fixed inset-0 bg-black/60"
              />
              <motion.aside
                initial={{ x: -280 }}
                animate={{ x: 0 }}
                exit={{ x: -280 }}
                transition={{ duration: 0.22 }}
                className={`relative w-64 max-w-[82vw] ${sidebarVariant} flex flex-col h-full z-10 text-white`}
              >
                <div className="h-16 flex items-center justify-between px-4 border-b border-white/10">
                  <span className="text-sm font-extrabold tracking-tight">FirstGear 360</span>
                  <button
                    type="button"
                    onClick={() => setMobileOpen(false)}
                    aria-label="Close navigation menu"
                    className="text-white/70 hover:text-white"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
                <nav className="flex-1 overflow-y-auto px-3 py-4 flex flex-col gap-1">
                  {navItems.map((item) => {
                    const Icon = item.icon;
                    const active = pathname === item.href;
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        className={`fg-nav-link ${active ? "fg-nav-link-active" : ""}`}
                      >
                        <Icon className="w-4 h-4" />
                        <span>{item.label}</span>
                      </Link>
                    );
                  })}
                </nav>
                <div className="p-3 border-t border-white/10">
                  <button type="button" onClick={logout} className="w-full fg-nav-link text-rose-300">
                    <LogOut className="w-4 h-4" />
                    <span>Sign Out</span>
                  </button>
                </div>
              </motion.aside>
            </div>
          )}
        </AnimatePresence>

        {/* Main Workspace Content */}
        <motion.main
          key={pathname}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
          className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 max-w-[1460px] w-full mx-auto"
        >
          {children}
        </motion.main>
      </div>
    </div>
  );
}
