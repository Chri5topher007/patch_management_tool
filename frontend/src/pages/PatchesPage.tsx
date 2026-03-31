import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Search, RefreshCw, Zap, AlertTriangle } from "lucide-react";
import { patchesApi } from "../api/endpoints";
import SeverityBadge from "../components/ui/SeverityBadge";
import Pagination from "../components/ui/Pagination";
import toast from "react-hot-toast";

export default function PatchesPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["patches", page, search, severity],
    queryFn: () => patchesApi.list({ page, page_size: 20, search: search || undefined, severity: severity || undefined }).then((r) => r.data),
  });

  const { data: stats } = useQuery({
    queryKey: ["patches-stats"],
    queryFn: () => patchesApi.stats().then((r) => r.data),
  });

  const syncMutation = useMutation({
    mutationFn: () => patchesApi.sync(),
    onSuccess: () => toast.success("Patch sync triggered"),
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Patches</h1>
          <p className="text-sm text-gray-500">Centralized patch repository</p>
        </div>
        <button onClick={() => syncMutation.mutate()} className="btn-primary" disabled={syncMutation.isPending}>
          <RefreshCw className={`w-4 h-4 ${syncMutation.isPending ? "animate-spin" : ""}`} />
          Sync Patches
        </button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
          {Object.entries(stats.by_severity || {}).map(([sev, count]: any) => (
            <div key={sev} className="card p-3 text-center">
              <SeverityBadge severity={sev} />
              <p className="text-xl font-bold mt-1">{count}</p>
            </div>
          ))}
        </div>
      )}

      {/* Filters */}
      <div className="card p-4 flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 min-w-48">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input className="input pl-9" placeholder="Search by title or KB..." value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        </div>
        <select className="input w-40" value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1); }}>
          <option value="">All Severities</option>
          {["critical", "high", "medium", "low", "informational"].map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {["Patch ID", "Title", "Severity", "Category", "Vendor", "CVSS", "Exploit", "Released", ""].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading && <tr><td colSpan={9} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>}
            {!isLoading && data?.items.length === 0 && (
              <tr><td colSpan={9} className="px-4 py-8 text-center text-gray-400">No patches found</td></tr>
            )}
            {data?.items.map((p: any) => (
              <tr key={p.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 font-mono text-xs text-gray-700">{p.patch_uid}</td>
                <td className="px-4 py-3 max-w-xs">
                  <div className="flex items-start gap-1">
                    {p.actively_exploited && <AlertTriangle className="w-3 h-3 text-red-500 flex-shrink-0 mt-0.5" />}
                    <span className="line-clamp-2">{p.title}</span>
                  </div>
                </td>
                <td className="px-4 py-3"><SeverityBadge severity={p.severity} /></td>
                <td className="px-4 py-3 text-gray-500 text-xs">{p.category}</td>
                <td className="px-4 py-3 text-gray-600">{p.vendor}</td>
                <td className="px-4 py-3 text-gray-600">{p.cvss_score?.toFixed(1) || "—"}</td>
                <td className="px-4 py-3">
                  {p.exploit_available ? <Zap className="w-4 h-4 text-orange-500" /> : <span className="text-gray-300">—</span>}
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {p.release_date ? new Date(p.release_date).toLocaleDateString() : "—"}
                </td>
                <td className="px-4 py-3">
                  <button className="text-primary-600 hover:underline text-xs">Details</button>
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
