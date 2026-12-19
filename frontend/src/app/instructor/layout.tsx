"use client";

import React from "react";
import {
  Bell,
  CalendarClock,
  CalendarOff,
  CarFront,
  ClipboardCheck,
  LayoutDashboard,
  UserCircle,
  Users,
} from "lucide-react";
import { NavItem, PortalShell } from "@/components/PortalShell";

const instructorNav: NavItem[] = [
  { label: "Dashboard", href: "/instructor/dashboard", icon: LayoutDashboard },
  { label: "My Students", href: "/instructor/students", icon: Users },
  { label: "Schedule", href: "/instructor/schedule", icon: CalendarClock },
  { label: "Evaluations", href: "/instructor/evaluations", icon: ClipboardCheck },
  { label: "Leave Requests", href: "/instructor/leave", icon: CalendarOff },
  { label: "Vehicle & Reports", href: "/instructor/vehicles", icon: CarFront },
  { label: "Notifications", href: "/instructor/notifications", icon: Bell },
  { label: "Profile", href: "/instructor/profile", icon: UserCircle },
];

export default function InstructorLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell
      portal="instructor"
      allowedRole="INSTRUCTOR"
      title="Instructor Workspace"
      navItems={instructorNav}
    >
      {children}
    </PortalShell>
  );
}
