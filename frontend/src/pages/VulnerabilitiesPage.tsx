import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, Zap, ShieldAlert } from "lucide-react";
import { vulnsApi } from "../api/endpoints";
import SeverityBadge from "../components/ui/SeverityBadge";
import Pagination from "../components/ui/Pagination";
import StatCard from "../components/ui/StatCard";
import { Bug, AlertTriangle } from "lucide-react";

export default function VulnerabilitiesPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["vulnerabilities", page, search, severity],
    queryFn: () => vulnsApi.list({ page, page_size: 20, search: search || undefined, severity: severity || undefined }).then((r) => r.data),
  });

  const { data: stats } = useQuery({
    queryKey: ["vuln-stats"],
    queryFn: () => vulnsApi.stats().then((r) => r.data),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Vulnerabilities</h1>
        <p className="text-sm text-gray-500">CVE tracking and risk assessment</p>
      </div>

      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Total CVEs" value={stats.total} icon={Bug} color="blue" />
          <StatCard title="Open" value={stats.open} icon={AlertTriangle} color="red" />
          <StatCard title="With Exploit" value={stats.exploit_available} icon={Zap} color="yellow" />
          <StatCard title="Patched This Month" value={stats.patched_this_month} icon={ShieldAlert} color="green" />
        </div>
      )}

      <div className="card p-4 flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 min-w-48">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input className="input pl-9" placeholder="Search CVE ID or title..." value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        </div>
        <select className="input w-40" value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1); }}>
          <option value="">All Severities</option>
          {["critical", "high", "medium", "low"].map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {["CVE ID", "Title", "Severity", "CVSS v3", "Exploit", "Patch Available", "Published"].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading && <tr><td colSpan={7} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>}
            {!isLoading && data?.items.length === 0 && (
              <tr><td colSpan={7} className="px-4 py-8 text-center text-gray-400">No vulnerabilities found</td></tr>
            )}
            {data?.items.map((v: any) => (
              <tr key={v.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 font-mono text-xs text-primary-700 font-semibold">{v.cve_id}</td>
                <td className="px-4 py-3 max-w-xs">
                  <span className="line-clamp-2 text-gray-800">{v.title || v.description?.slice(0, 80) || "—"}</span>
                </td>
                <td className="px-4 py-3"><SeverityBadge severity={v.severity} /></td>
                <td className="px-4 py-3 font-medium text-gray-800">{v.cvss_v3_score?.toFixed(1) || "—"}</td>
                <td className="px-4 py-3">
                  {v.exploit_available
                    ? <span className="badge bg-orange-100 text-orange-700">Available</span>
                    : <span className="text-gray-400 text-xs">None</span>}
                </td>
                <td className="px-4 py-3">
                  {v.patch_available
                    ? <span className="badge-success">Yes</span>
                    : <span className="badge bg-red-100 text-red-700">No</span>}
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {v.published_date ? new Date(v.published_date).toLocaleDateString() : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-4 pb-4">
          <Pagination page={page} totalPages={data?.total_pages ?? 1} onPageChange={setPage} />
        </div>
      </div>
    </div>
  );
}
