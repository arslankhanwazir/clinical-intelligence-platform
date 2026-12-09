"use client";

import { useRef, type ReactNode, type PointerEvent as ReactPointerEvent } from "react";
import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";

type Props = {
  children: ReactNode;
  className?: string;
  /** Maximum tilt in degrees on each axis. */
  max?: number;
  /** Index used to stagger the entrance. */
  index?: number;
  /** Whole-card click action. The card tilts while hovered, so a click on the card is the reliable target. */
  onActivate?: () => void;
};

// 3D tilt card: follows the pointer on a spring, moves a glare highlight, and lifts with depth.
// Pointer-only enhancement; keyboard users get the same content without any tilt.
export function TiltCard({ children, className = "", max = 8, index = 0, onActivate }: Props) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const px = useMotionValue(0.5);
  const py = useMotionValue(0.5);

  const rx = useSpring(useTransform(py, [0, 1], [max, -max]), { stiffness: 220, damping: 22, mass: 0.6 });
  const ry = useSpring(useTransform(px, [0, 1], [-max, max]), { stiffness: 220, damping: 22, mass: 0.6 });
  const glareX = useTransform(px, [0, 1], ["0%", "100%"]);
  const glareY = useTransform(py, [0, 1], ["0%", "100%"]);
  const glare = useTransform([glareX, glareY], ([x, y]) => `radial-gradient(circle at ${x} ${y}, rgba(255,255,255,.55), rgba(255,255,255,0) 55%)`);

  const onMove = (e: ReactPointerEvent<HTMLDivElement>) => {
    if (reduce || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    px.set((e.clientX - r.left) / r.width);
    py.set((e.clientY - r.top) / r.height);
  };
  const onLeave = () => {
    px.set(0.5);
    py.set(0.5);
  };

  return (
    <motion.div
      ref={ref}
      className={`tilt-card ${className}`}
      onPointerMove={onMove}
      onPointerLeave={onLeave}
      onClick={onActivate}
      initial={reduce ? false : { y: 22, scale: 0.98 }}
      animate={{ y: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 180, damping: 22, delay: 0.06 * index }}
      style={reduce ? undefined : { rotateX: rx, rotateY: ry, transformPerspective: 900 }}
    >
      <motion.span className="tilt-glare" aria-hidden="true" style={reduce ? { display: "none" } : { background: glare }} />
      <div className="tilt-inner">{children}</div>
    </motion.div>
  );
}
