"use client";

import { useEffect, useRef, useState } from "react";
import { animate, useReducedMotion } from "motion/react";

// Counts from 0 to `value` when it first appears and whenever it changes.
// Shows the final value immediately under reduced motion.
export function AnimatedNumber({ value, pad = 2, duration = 1.1, className = "" }: { value: number; pad?: number; duration?: number; className?: string }) {
  const reduce = useReducedMotion();
  const [display, setDisplay] = useState(reduce ? value : 0);
  const fromRef = useRef(0);

  useEffect(() => {
    if (reduce) {
      setDisplay(value);
      fromRef.current = value;
      return;
    }
    const controls = animate(fromRef.current, value, {
      duration,
      ease: [0.2, 0.8, 0.2, 1],
      onUpdate: (v) => setDisplay(Math.round(v)),
      onComplete: () => { fromRef.current = value; },
    });
    return () => controls.stop();
  }, [value, duration, reduce]);

  return <span className={className} style={{ fontVariantNumeric: "tabular-nums" }}>{String(display).padStart(pad, "0")}</span>;
}
