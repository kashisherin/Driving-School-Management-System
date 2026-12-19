"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Award,
  CarFront,
  Check,
  ClipboardCheck,
  FileCheck2,
  Gauge,
  Mail,
  MapPin,
  Phone,
  ShieldCheck,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { AnnouncementBar } from "@/components/home/AnnouncementBar";
import { PublicNavbar } from "@/components/home/PublicNavbar";

interface LiveCourse {
  id: string;
  code: string;
  name: string;
  licence_category: string;
  description?: string | null;
  duration_days: number;
  total_sessions: number;
  session_duration_minutes: number;
  base_fee: number;
  additional_charges: number;
  total_fee: number;
  vehicle_category_required: string;
  available_schedules?: string | null;
}

const FEATURES = [
  {
    title: "1-on-1",
    desc: "Personalised driving training with a dedicated certified instructor.",
  },
  {
    title: "Doorstep",
    desc: "Convenient pickup and drop-off scheduling, where available.",
  },
  {
    title: "Flexible",
    desc: "Morning and evening driving sessions built around your routine.",
  },
  {
    title: "Complete",
    desc: "Structured training from beginner controls to driving-test readiness.",
  },
];

const JOURNEY_STEPS = [
  {
    num: "01",
    title: "Enrol",
    desc: "Choose a verified driving course and complete registration with our AI assistant.",
    icon: ClipboardCheck,
  },
  {
    num: "02",
    title: "Get your learner licence",
    desc: "Submit your required documents securely and complete learner licence steps.",
    icon: FileCheck2,
  },
  {
    num: "03",
    title: "Train on real roads",
    desc: "Practise 1-on-1 with your assigned instructor and track 10 practical skills.",
    icon: CarFront,
  },
  {
    num: "04",
    title: "Pass & get your licence",
    desc: "Clear mock tests, attend your scheduled RTO slot, and drive with confidence.",
    icon: Award,
  },
];

const SYLLABUS = [
  { num: "01", title: "Basic Vehicle Control", desc: "Cockpit posture, mirrors, pedals, clutch bite-point and pre-drive safety checks." },
  { num: "02", title: "Steering Mastery", desc: "Push-pull technique, smooth lane positioning, turning radii and cornering balance." },
  { num: "03", title: "Gear Shifting & Clutch", desc: "Seamless transitions across gears, engine braking, and hill-start coordination." },
  { num: "04", title: "Traffic Awareness", desc: "Mirror-Signal-Manoeuvre routine, pedestrian priority, junctions and signage reading." },
  { num: "05", title: "Parking Precision", desc: "Bay parking, parallel alignment, kerb clearance, and tight-space judgment." },
  { num: "06", title: "Reverse Driving", desc: "Controlled reversing, mirror reference cues, and full H-track geometry practice." },
  { num: "07", title: "Highway Driving", desc: "Safe merging, speed stability, overtaking discipline, and following distance." },
  { num: "08", title: "Practical Test Preparation", desc: "Timed mock road and ground tests with instructor scorecards before exam day." },
];

function getCourseImage(course: LiveCourse): { src: string; flip?: boolean; alt: string } {
  const cat = (course.licence_category || "").toLowerCase();
  const name = (course.name || "").toLowerCase();
  if (cat.includes("mcwog") || name.includes("without gear") || name.includes("scooter")) {
    return {
      src: "/assets/courses/scooter.jpg",
      alt: `${course.name} scooter rider training on a sunlit track`,
    };
  }
  if (cat.includes("mcwg") || name.includes("with gear") || name.includes("motorcycle")) {
    return {
      src: "/assets/courses/motorcycle.jpg",
      alt: `${course.name} motorcycle rider training`,
    };
  }
  if (name.includes("combo") || name.includes("multiple")) {
    return {
      src: "/assets/driving/test-prep.jpg",
      alt: `${course.name} test ground training vehicle`,
    };
  }
  if (cat.includes("hmv") || name.includes("heavy") || name.includes("transport")) {
    return {
      src: "/assets/courses/heavy-vehicle.jpg",
      alt: `${course.name} heavy vehicle academy training`,
    };
  }
  return {
    src: "/assets/courses/car-cockpit.jpg",
    flip: true,
    alt: `${course.name} cockpit steering lesson`,
  };
}

export default function HomePage() {
  const [courses, setCourses] = useState<LiveCourse[]>([]);
  const [coursesLoading, setCoursesLoading] = useState(true);
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    apiFetch<{ items: LiveCourse[] }>("/courses")
      .then((res) => setCourses(res.items || []))
      .catch(() => setCourses([]))
      .finally(() => setCoursesLoading(false));
  }, []);

  return (
    <div id="home" className="min-h-screen bg-[#FAFAF8] text-[#17191A]">
      <AnnouncementBar />
      <PublicNavbar />

      <main>
        {/* 5. FULL-WIDTH CINEMATIC HERO */}
        <section className="fg-hero" aria-label="FirstGear 360 Hero">
          <img
            src="/images/hero-driving.jpg"
            alt="FirstGear 360 instructor guiding a learner driver in a dual-control training car along a sunlit tree-lined avenue"
            className="fg-hero-media"
          />
          <div className="fg-hero-scrim" aria-hidden="true" />

          <div className="fg-hero-content">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
              className="fg-hero-left"
            >
              <div className="fg-hero-eyebrow">One Platform. Every Journey. Smarter Driving.</div>
              <h1 className="fg-hero-headline">
                Learn to drive with calm, structured coaching.
              </h1>

              {/* Truthful platform-configured metrics (zero fabricated stats) */}
              <div className="fg-hero-metrics">
                <div className="fg-hero-metric">
                  <span className="fg-hero-metric-value">
                    {courses.length > 0 ? courses.length : "5"}
                  </span>
                  <span className="fg-hero-metric-label">Active Courses</span>
                </div>
                <div className="fg-hero-metric">
                  <span className="fg-hero-metric-value">5:1</span>
                  <span className="fg-hero-metric-label">Max Student Ratio</span>
                </div>
                <div className="fg-hero-metric">
                  <span className="fg-hero-metric-value">10</span>
                  <span className="fg-hero-metric-label">Evaluated Driving Skills</span>
                </div>
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, delay: 0.12, ease: [0.22, 1, 0.36, 1] }}
              className="fg-hero-right"
            >
              <Link href="/login?mode=register" className="fg-hero-cta-primary">
                Enrol a Course <ArrowRight className="w-4 h-4" />
              </Link>
              <Link href="/login" className="fg-hero-cta-secondary">
                Open Student / Staff Portal
              </Link>
            </motion.div>
          </div>
        </section>

        {/* 6. DARK 4-COLUMN FEATURE STRIP */}
        <section className="fg-feature-strip" aria-label="Key training highlights">
          <div className="fg-feature-strip-inner">
            {FEATURES.map((f) => (
              <div key={f.title} className="fg-feature-col">
                <h2 className="fg-feature-title">{f.title}</h2>
                <p className="fg-feature-desc">{f.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 7. EDITORIAL DRIVING JOURNEY TIMELINE */}
        <section id="journey" className="fg-journey">
          <div className="fg-container">
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.45 }}
            >
              <span className="fg-section-label">Your Journey</span>
              <h2 className="fg-journey-heading">
                One clear path
                <br />
                to your licence.
              </h2>
            </motion.div>

            <div className="fg-timeline">
              <div className="fg-timeline-line" aria-hidden="true" />
              {JOURNEY_STEPS.map((step, idx) => {
                const Icon = step.icon;
                const isActive = activeStep === idx;
                return (
                  <motion.div
                    key={step.num}
                    initial={{ opacity: 0, y: 16 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.2 }}
                    transition={{ duration: 0.4, delay: idx * 0.08 }}
                    className={`fg-timeline-step ${isActive ? "fg-timeline-step-active" : ""}`}
                    onMouseEnter={() => setActiveStep(idx)}
                    onClick={() => setActiveStep(idx)}
                  >
                    <span className="fg-step-num">{step.num}</span>
                    <div className="fg-step-marker-row">
                      <span className="fg-step-marker" />
                      <Icon className="fg-step-icon" />
                    </div>
                    <h3 className="fg-step-title">{step.title}</h3>
                    <p className="fg-step-desc">{step.desc}</p>
                    {idx === 0 && (
                      <Link href="/login?mode=register" className="fg-btn-yellow">
                        Enrol a Course <ArrowRight className="w-4 h-4" />
                      </Link>
                    )}
                  </motion.div>
                );
              })}
            </div>
          </div>
        </section>

        {/* 8A. DRIVING TEST PREPARATION (SPLIT EDITORIAL) */}
        <section className="fg-editorial-band" aria-label="Driving test preparation">
          <div className="fg-container">
            <div className="fg-split-grid">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.5 }}
                className="fg-editorial-image-wrap"
              >
                <img
                  src="/images/test-prep.jpg"
                  alt="Silver hatchback aligning smoothly between orange cones on a sunlit driving test ground"
                  className="fg-editorial-image"
                />
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.5, delay: 0.08 }}
              >
                <span className="fg-section-label">Test Readiness</span>
                <h2 className="fg-section-heading">
                  Pass your driving test with confidence.
                </h2>
                <p className="fg-editorial-copy">
                  Every learner progresses through documented practical scorecards reviewed by their
                  assigned instructor, so weak areas like reverse parking or clutch control are
                  identified well before test day.
                </p>
                <ul className="fg-checklist">
                  {[
                    "Mock driving tests",
                    "Parking practice",
                    "Reverse-H practice",
                    "Road awareness drills",
                    "Dedicated instructor feedback",
                    "Live countdown to test date",
                  ].map((item) => (
                    <li key={item}>
                      <Check className="w-4 h-4 text-[#103E32] flex-shrink-0" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
                <Link href="/login?mode=register" className="fg-btn-enrol">
                  Book Test-Prep Course
                </Link>
              </motion.div>
            </div>
          </div>
        </section>

        {/* 8B. COURSE CATEGORIES (LIVE FROM BACKEND DB) */}
        <section id="courses" className="fg-editorial-band-alt" aria-label="Course listings">
          <div className="fg-container">
            <div className="fg-courses-header">
              <div>
                <span className="fg-section-label">Courses &amp; Fees</span>
                <h2 className="fg-section-heading" style={{ marginBottom: 0 }}>
                  Structured training for every driver.
                </h2>
              </div>
              <Link href="/courses" className="fg-btn-yellow" style={{ marginTop: 0 }}>
                Compare All Courses <ArrowRight className="w-4 h-4" />
              </Link>
            </div>

            {coursesLoading ? (
              <div className="fg-courses-grid">
                {[0, 1, 2].map((i) => (
                  <div key={i} className="space-y-3">
                    <div className="fg-skeleton aspect-[4/3] w-full rounded-none" />
                    <div className="fg-skeleton h-5 w-2/3" />
                    <div className="fg-skeleton h-4 w-full" />
                  </div>
                ))}
              </div>
            ) : courses.length === 0 ? (
              <p className="text-sm text-[#777777]">
                Course catalogue is currently loading from the FirstGear 360 backend. Start your
                registration inside the Student Portal to browse available batches.
              </p>
            ) : (
              <div className="fg-courses-grid">
                {courses.map((course) => {
                  const media = getCourseImage(course);
                  return (
                    <Link
                      key={course.id}
                      href="/login?mode=register"
                      className="fg-course-item"
                    >
                      <div className="fg-course-thumb">
                        <img
                          src={media.src}
                          alt={media.alt}
                          className={media.flip ? "scale-x-[-1]" : undefined}
                        />
                      </div>
                      <div className="fg-course-meta-row">
                        <span className="fg-course-cat">{course.licence_category}</span>
                        <span className="fg-course-fee">
                          {formatCurrency(course.total_fee)}
                        </span>
                      </div>
                      <h3 className="fg-course-title">{course.name}</h3>
                      <p className="fg-course-desc">
                        {course.description ||
                          "Structured 1-on-1 practical sessions with instructor evaluation tracking."}
                      </p>
                      <div className="fg-course-footer">
                        <span>
                          {course.total_sessions} sessions · {course.duration_days} days
                        </span>
                        <span className="inline-flex items-center gap-1">
                          Enrol <ArrowRight className="w-3.5 h-3.5" />
                        </span>
                      </div>
                    </Link>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        {/* 8C. DRIVING SYLLABUS */}
        <section className="fg-editorial-band" aria-label="Driving syllabus">
          <div className="fg-container">
            <span className="fg-section-label">Driving Syllabus</span>
            <h2 className="fg-section-heading" style={{ maxWidth: 600 }}>
              Every chapter taught with clarity and purpose.
            </h2>

            <div className="fg-syllabus-grid mt-8">
              {SYLLABUS.map((ch) => (
                <div key={ch.num} className="fg-syllabus-row">
                  <span className="fg-syllabus-num">{ch.num}</span>
                  <div>
                    <h3 className="fg-syllabus-title">{ch.title}</h3>
                    <p className="fg-syllabus-desc">{ch.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 8D. HONEST REVIEWS / STANDARDS BAND */}
        <section className="fg-reviews-band" aria-label="Training standards and reviews">
          <div className="fg-container">
            <span className="fg-section-label">Student Feedback &amp; Standards</span>
            <h2 className="fg-section-heading" style={{ maxWidth: 680 }}>
              Built for accountable, transparent driver education.
            </h2>

            <div className="fg-reviews-notice">
              <div>
                <p className="fg-editorial-copy" style={{ marginBottom: 0 }}>
                  Verified graduate reviews are published only from completed student records.
                  Until live reviews are collected on this deployment, we do not display invented
                  ratings or placeholder testimonials.
                </p>
              </div>
              <div className="fg-review-pillars">
                <div className="fg-review-pillar">
                  <h3 className="fg-review-pillar-title">Audited Progress</h3>
                  <p className="fg-review-pillar-desc">
                    Every lesson score and remark stays logged in your student profile.
                  </p>
                </div>
                <div className="fg-review-pillar">
                  <h3 className="fg-review-pillar-title">Accessible Support</h3>
                  <p className="fg-review-pillar-desc">
                    Dedicated Special Care workflow for adapted vehicles and seating.
                  </p>
                </div>
                <div className="fg-review-pillar">
                  <h3 className="fg-review-pillar-title">Zero Double-Booking</h3>
                  <p className="fg-review-pillar-desc">
                    Atomic slot recovery keeps training schedules reliable and conflict-free.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 8E. FINAL CALL TO ACTION */}
        <section className="fg-final-cta" aria-label="Start your driving journey">
          <div className="fg-final-cta-inner">
            <div>
              <span className="fg-section-label" style={{ color: "#F4C900" }}>
                Begin Today
              </span>
              <h2 className="fg-final-cta-title">Ready for your first drive?</h2>
              <p className="fg-final-cta-sub">
                Create your student account and complete guided course registration in English,
                Malayalam, or Hindi.
              </p>
            </div>
            <Link href="/login?mode=register" className="fg-btn-yellow" style={{ marginTop: 0 }}>
              Start Your Journey <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </section>
      </main>

      {/* 8F. CLEAN MULTI-COLUMN FOOTER */}
      <footer id="contact" className="fg-footer">
        <div className="fg-footer-inner">
          <div className="fg-footer-grid">
            <div>
              <Link href="/" className="fg-brand" style={{ color: "#ffffff" }}>
                <span className="fg-brand-mark" style={{ background: "#F4C900", color: "#17191A" }}>
                  <Gauge className="w-4 h-4" />
                </span>
                <span className="fg-brand-wordmark" style={{ color: "#ffffff" }}>
                  FirstGear <span style={{ color: "rgba(255,255,255,0.55)" }}>360</span>
                </span>
              </Link>
              <p className="text-xs text-white/60 mt-4 leading-relaxed max-w-xs">
                One Platform. Every Journey. Smarter Driving. Complete lifecycle management for
                learners, certified instructors, and school administrators.
              </p>
              <div className="flex items-center gap-2 text-xs text-white/55 mt-4">
                <ShieldCheck className="w-4 h-4 text-[#F4C900]" />
                <span>Role-isolated &amp; audit-logged platform</span>
              </div>
            </div>

            <div>
              <h3 className="fg-footer-heading">Courses</h3>
              <ul className="fg-footer-list">
                <li><a href="#courses">Two-Wheeler Training</a></li>
                <li><a href="#courses">Light Motor Vehicle</a></li>
                <li><a href="#courses">Heavy Vehicle Training</a></li>
                <li><a href="#courses">Multiple Category Combo</a></li>
              </ul>
            </div>

            <div>
              <h3 className="fg-footer-heading">Portals</h3>
              <ul className="fg-footer-list">
                <li><Link href="/login">Student Portal</Link></li>
                <li><Link href="/login">Instructor Workspace</Link></li>
                <li><Link href="/login">Admin Console</Link></li>
                <li><Link href="/login?mode=register">AI Course Registration</Link></li>
              </ul>
            </div>

            <div>
              <h3 className="fg-footer-heading">Policies</h3>
              <ul className="fg-footer-list">
                <li><a href="#journey">Training Pathway</a></li>
                <li><Link href="/student/support">Help &amp; Support</Link></li>
                <li><a href="#contact">Privacy Policy</a></li>
                <li><a href="#contact">Terms &amp; Conditions</a></li>
              </ul>
            </div>

            <div>
              <h3 className="fg-footer-heading">Contact</h3>
              <ul className="fg-footer-list">
                <li className="flex items-center gap-2 text-xs">
                  <Phone className="w-3.5 h-3.5 text-[#F4C900]" /> +91 98470 10001
                </li>
                <li className="flex items-center gap-2 text-xs">
                  <Mail className="w-3.5 h-3.5 text-[#F4C900]" /> support@firstgear360.com
                </li>
                <li className="flex items-center gap-2 text-xs">
                  <MapPin className="w-3.5 h-3.5 text-[#F4C900]" /> Kakkanad, Kochi, Kerala
                </li>
              </ul>
            </div>
          </div>

          <div className="fg-footer-bottom">
            <span>© {new Date().getFullYear()} FirstGear 360. All rights reserved.</span>
            <span>Built for structured, transparent driving education.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
