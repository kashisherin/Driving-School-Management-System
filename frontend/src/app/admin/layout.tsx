"use client";

import React from "react";
import {
  Accessibility,
  BarChart3,
  Bell,
  BookOpen,
  CalendarClock,
  CalendarOff,
  CarFront,
  ClipboardList,
  CreditCard,
  Flag,
  GraduationCap,
  LayoutDashboard,
  ScrollText,
  Settings,
  UserCog,
} from "lucide-react";
import { NavItem, PortalShell } from "@/components/PortalShell";

const adminNav: NavItem[] = [
  { label: "Overview", href: "/admin/dashboard", icon: LayoutDashboard },
  { label: "Students", href: "/admin/students", icon: GraduationCap },
  { label: "Instructors", href: "/admin/instructors", icon: UserCog },
  { label: "Courses", href: "/admin/courses", icon: BookOpen },
  { label: "Registrations", href: "/admin/registrations", icon: ClipboardList },
  { label: "Scheduling", href: "/admin/scheduling", icon: CalendarClock },
  { label: "Leave Approvals", href: "/admin/leave", icon: CalendarOff },
  { label: "Vehicles & Fleet", href: "/admin/vehicles", icon: CarFront },
  { label: "Special Care", href: "/admin/special-care", icon: Accessibility },
  { label: "Payments", href: "/admin/payments", icon: CreditCard },
  { label: "Driving Tests", href: "/admin/tests", icon: Flag },
  { label: "Reports", href: "/admin/reports", icon: BarChart3 },
  { label: "Notifications", href: "/admin/notifications", icon: Bell },
  { label: "Settings", href: "/admin/settings", icon: Settings },
  { label: "Audit Logs", href: "/admin/audit-logs", icon: ScrollText },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell
      portal="admin"
      allowedRole="ADMIN"
      title="Administration Console"
      navItems={adminNav}
    >
      {children}
    </PortalShell>
  );
}
