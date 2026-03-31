import { useQuery } from "@tanstack/react-query";
import { Monitor, Shield, Bug, Rocket, AlertTriangle, CheckCircle, Clock, TrendingUp } from "lucide-react";
import { dashboardApi } from "../api/endpoints";
import StatCard from "../components/ui/StatCard";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend,
} from "recharts";
import SeverityBadge from "../components/ui/SeverityBadge";

export default function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => dashboardApi.getSummary().then((r) => r.data),
    refetchInterval: 60_000,
  });

  if (isLoading) return <div className="animate-pulse space-y-4"><div className="h-32 bg-gray-200 rounded-xl" /><div className="h-64 bg-gray-200 rounded-xl" /></div>;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">Real-time patch management overview</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Assets" value={data.total_assets} icon={Monitor} color="blue"
          subtitle={`${data.online_assets} online`} />
        <StatCard title="Critical Missing" value={data.critical_missing} icon={AlertTriangle} color="red"
          subtitle="patches needed" />
        <StatCard title="Open Vulnerabilities" value={data.open_vulns} icon={Bug} color="yellow"
          subtitle={`${data.critical_vulns} critical`} />
        <StatCard title="Compliance Score" value={`${data.avg_compliance_score}%`} icon={TrendingUp} color="green"
          subtitle={`${data.assets_below_threshold} below threshold`} />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Active Deployments" value={data.active_deployments} icon={Rocket} color="blue" />
        <StatCard title="Pending Approvals" value={data.pending_approvals} icon={Clock} color="yellow" />
        <StatCard title="Patched This Week" value={data.patches_deployed_week} icon={CheckCircle} color="green" />
        <StatCard title="Success Rate" value={`${data.deployment_success_rate}%`} icon={Shield} color="purple" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Compliance Trend */}
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Compliance Trend (7 Days)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={data.compliance_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: any) => `${v}%`} />
              <Area type="monotone" dataKey="score" stroke="#3b82f6" fill="#eff6ff" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Vulnerability Distribution */}
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Recent Activity</h3>
          <div className="space-y-3 max-h-56 overflow-y-auto">
            {data.recent_activity.length === 0 && (
              <p className="text-sm text-gray-400 text-center py-4">No recent activity</p>
            )}
            {data.recent_activity.map((a: any, i: number) => (
              <div key={i} className="flex items-start gap-3 text-sm">
                <div className="w-2 h-2 rounded-full bg-primary-500 mt-1.5 flex-shrink-0" />
                <div>
                  <span className="font-medium">{a.action}</span>{" "}
                  <span className="text-gray-500">{a.resource_type}</span>
                  {a.resource_name && <span className="text-gray-500"> — {a.resource_name}</span>}
                  <div className="text-xs text-gray-400">{new Date(a.timestamp).toLocaleString()}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Top Risks */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Vulnerable Assets */}
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Top Vulnerable Assets</h3>
          {data.top_vulnerable_assets.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-4">No vulnerabilities detected</p>
          ) : (
            <div className="space-y-3">
              {data.top_vulnerable_assets.map((a: any) => (
                <div key={a.id} className="flex items-center justify-between text-sm">
                  <span className="font-medium text-gray-800">{a.hostname}</span>
                  <span className="badge-critical">{a.vuln_count} vulns</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Top Missing Patches */}
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Top Missing Patches</h3>
          {data.top_missing_patches.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-4">All patches up to date</p>
          ) : (
            <div className="space-y-3">
              {data.top_missing_patches.map((p: any) => (
                <div key={p.id} className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-gray-800 truncate flex-1">{p.title}</span>
                  <SeverityBadge severity={p.severity} />
                  <span className="text-xs text-gray-500 whitespace-nowrap">{p.missing_count} assets</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
