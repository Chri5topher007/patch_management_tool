import { clsx } from "clsx";

const map: Record<string, string> = {
  critical: "badge-critical",
  high:     "badge-high",
  medium:   "badge-medium",
  low:      "badge-low",
  none:     "badge bg-gray-100 text-gray-600",
};

export default function SeverityBadge({ severity }: { severity: string }) {
  return (
    <span className={clsx(map[severity?.toLowerCase()] ?? "badge bg-gray-100 text-gray-600")}>
      {severity}
    </span>
  );
}
