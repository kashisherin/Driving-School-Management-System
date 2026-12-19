"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { Gauge, Menu, X } from "lucide-react";

const NAV_LINKS = [
  { label: "Home", href: "/" },
  { label: "Courses", href: "/courses" },
  { label: "About", href: "/#journey" },
  { label: "Contact", href: "/#contact" },
  { label: "Student Portal", href: "/login" },
];

export function PublicNavbar() {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header className={`fg-navbar ${scrolled ? "fg-navbar-scrolled" : ""}`}>
      <div className="fg-navbar-inner">
        <Link href="/" className="fg-brand" aria-label="FirstGear 360 home">
          <span className="fg-brand-mark">
            <Gauge className="w-4 h-4" />
          </span>
          <span className="fg-brand-wordmark">
            FirstGear <span>360</span>
          </span>
        </Link>

        <nav className="fg-nav-links" aria-label="Primary navigation">
          {NAV_LINKS.map((item) => (
            <Link key={item.label} href={item.href} className="fg-nav-item">
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="fg-nav-actions">
          <Link href="/login?mode=register" className="fg-btn-enrol">
            Enrol Now
          </Link>
          <button
            type="button"
            className="fg-hamburger"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((v) => !v)}
          >
            {menuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {menuOpen && (
          <motion.nav
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="fg-mobile-menu lg:hidden"
            aria-label="Mobile navigation"
          >
            {NAV_LINKS.map((item) => (
              <Link
                key={item.label}
                href={item.href}
                onClick={() => setMenuOpen(false)}
              >
                {item.label}
              </Link>
            ))}
            <Link
              href="/login?mode=register"
              onClick={() => setMenuOpen(false)}
              className="fg-btn-enrol mt-2"
            >
              Enrol Now
            </Link>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
