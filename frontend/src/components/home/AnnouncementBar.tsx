"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";

export function AnnouncementBar() {
  return (
    <div className="fg-announcement" role="region" aria-label="Special announcement">
      <div className="fg-announcement-inner">
        <span className="fg-announcement-lights" aria-hidden="true">
          <span className="fg-light-dot" />
          <span className="fg-light-dot" />
          <span className="fg-light-dot" />
        </span>
        <span className="fg-announcement-label">FirstGear 360</span>
        <span className="fg-announcement-text">
          Book your driving course today — flexible morning &amp; evening batches available.
        </span>
        <span className="fg-announcement-sep" aria-hidden="true">
          |
        </span>
        <Link href="/login?mode=register" className="fg-announcement-badge">
          Enrol Now <ArrowRight className="w-3 h-3" />
        </Link>
      </div>
    </div>
  );
}
