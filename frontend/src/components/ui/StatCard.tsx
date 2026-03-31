import { LucideIcon } from "lucide-react";
import { clsx } from "clsx";

interface StatCardProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  trend?: string;
  color?: "blue" | "red" | "yellow" | "green" | "purple";
  subtitle?: string;
}

const colorMap = {
  blue:   { bg: "bg-blue-50",   icon: "text-blue-600",   border: "border-blue-100" },
  red:    { bg: "bg-red-50",    icon: "text-red-600",    border: "border-red-100" },
  yellow: { bg: "bg-yellow-50", icon: "text-yellow-600", border: "border-yellow-100" },
  green:  { bg: "bg-green-50",  icon: "text-green-600",  border: "border-green-100" },
  purple: { bg: "bg-purple-50", icon: "text-purple-600", border: "border-purple-100" },
};

export default function StatCard({ title, value, icon: Icon, color = "blue", subtitle }: StatCardProps) {
  const c = colorMap[color];
  return (
    <div className={clsx("card p-5 border", c.border)}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-gray-400">{subtitle}</p>}
        </div>
        <div className={clsx("p-3 rounded-xl", c.bg)}>
          <Icon className={clsx("w-6 h-6", c.icon)} />
        </div>
      </div>
    </div>
  );
}
