"use client";

import React from "react";
import {
  Accessibility,
  Bell,
  CalendarClock,
  CalendarOff,
  CreditCard,
  HelpCircle,
  Home,
  MessageSquareText,
  TrendingUp,
  UserCircle,
} from "lucide-react";
import { NavItem, PortalShell } from "@/components/PortalShell";

const studentNav: NavItem[] = [
  { label: "Home", href: "/student/dashboard", icon: Home },
  { label: "Course Registration", href: "/student/registration", icon: MessageSquareText },
  { label: "My Progress", href: "/student/progress", icon: TrendingUp },
  { label: "Leave Management", href: "/student/leave", icon: CalendarOff },
  { label: "Special Care", href: "/student/special-care", icon: Accessibility },
  { label: "My Schedule", href: "/student/schedule", icon: CalendarClock },
  { label: "Payments", href: "/student/payments", icon: CreditCard },
  { label: "Notifications", href: "/student/notifications", icon: Bell },
  { label: "My Profile", href: "/student/profile", icon: UserCircle },
  { label: "Help and Support", href: "/student/support", icon: HelpCircle },
];

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell
      portal="student"
      allowedRole="STUDENT"
      title="Student Learning Portal"
      navItems={studentNav}
    >
      {children}
    </PortalShell>
  );
}
