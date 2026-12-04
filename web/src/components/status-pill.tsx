import type { ReactNode } from "react";

type Tone = "neutral" | "success" | "warning" | "danger" | "info";
const toneClasses: Record<Tone, string> = {
  neutral: "status-neutral",
  success: "status-success",
  warning: "status-warning",
  danger: "status-danger",
  info: "status-info"
};

export function StatusPill({
  children,
  tone = "neutral",
  icon
}: {
  children: ReactNode;
  tone?: Tone;
  icon?: ReactNode;
}) {
  return (
    <span className={["status-pill", toneClasses[tone]].join(" ")}>
      {icon ?? <span className="dot" aria-hidden="true" />}
      {children}
    </span>
  );
}
