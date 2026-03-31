import { NavLink } from "react-router-dom";
import {
  LayoutDashboard, Monitor, Shield, Bug, Rocket,
  FileBarChart, ScrollText, Users, Settings, ShieldCheck,
} from "lucide-react";
import { clsx } from "clsx";

const navItems = [
  { to: "/dashboard",        icon: LayoutDashboard, label: "Dashboard" },
  { to: "/assets",           icon: Monitor,         label: "Assets" },
  { to: "/patches",          icon: Shield,          label: "Patches" },
  { to: "/vulnerabilities",  icon: Bug,             label: "Vulnerabilities" },
  { to: "/deployments",      icon: Rocket,          label: "Deployments" },
  { to: "/reports",          icon: FileBarChart,    label: "Reports" },
  { to: "/audit",            icon: ScrollText,      label: "Audit Logs" },
  { to: "/users",            icon: Users,           label: "Users" },
  { to: "/settings",         icon: Settings,        label: "Settings" },
];

export default function Sidebar() {
  return (
    <aside className="w-60 bg-gray-900 text-white flex flex-col">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-gray-700">
        <ShieldCheck className="w-7 h-7 text-primary-400" />
        <span className="font-bold text-lg tracking-tight">PatchManager</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              clsx(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:bg-gray-800 hover:text-white"
              )
            }
          >
            <Icon className="w-4 h-4 flex-shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-3 border-t border-gray-700 text-xs text-gray-500">
        v1.0.0 — Enterprise Edition
      </div>
    </aside>
  );
}
