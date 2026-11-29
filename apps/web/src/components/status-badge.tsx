import { Badge, type BadgeProps } from "@/components/ui/badge";

export function StatusBadge({ status }: { status: string }) {
  const variant: BadgeProps["variant"] =
    status === "Applicable" || status === "Approved demo fixture" || status === "Completed"
      ? "success"
      : status === "Awaiting local model" || status === "Needs review"
        ? "warning"
        : status === "Evidence not found" || status === "Data conflict"
          ? "danger"
          : "neutral";

  return <Badge variant={variant}>{status}</Badge>;
}
