import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Plus, Search, RefreshCw, Monitor } from "lucide-react";
import { assetsApi } from "../api/endpoints";
import SeverityBadge from "../components/ui/SeverityBadge";
import Pagination from "../components/ui/Pagination";
import { clsx } from "clsx";

const statusColors: Record<string, string> = {
  online: "bg-green-100 text-green-700",
  offline: "bg-red-100 text-red-700",
  maintenance: "bg-yellow-100 text-yellow-700",
  decommissioned: "bg-gray-100 text-gray-600",
};

export default function AssetsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["assets", page, search],
    queryFn: () => assetsApi.list({ page, page_size: 20, search: search || undefined }).then((r) => r.data),
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Assets</h1>
          <p className="text-sm text-gray-500">Manage and monitor all endpoints</p>
        </div>
        <button className="btn-primary">
          <Plus className="w-4 h-4" /> Add Asset
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4 flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            className="input pl-9"
            placeholder="Search hostname or IP..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
        <button onClick={() => refetch()} className="btn-secondary">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {["Hostname", "IP Address", "OS", "Status", "Compliance", "Risk", "Last Seen", ""].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading && (
              <tr><td colSpan={8} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>
            )}
            {!isLoading && data?.items.length === 0 && (
              <tr><td colSpan={8} className="px-4 py-8 text-center text-gray-400">No assets found</td></tr>
            )}
            {data?.items.map((asset: any) => (
              <tr key={asset.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <Monitor className="w-4 h-4 text-gray-400 flex-shrink-0" />
                    <Link to={`/assets/${asset.id}`} className="font-medium text-primary-600 hover:underline">
                      {asset.hostname}
                    </Link>
                  </div>
                </td>
                <td className="px-4 py-3 text-gray-600">{asset.ip_address}</td>
                <td className="px-4 py-3 text-gray-600">{asset.os_name || asset.os_type}</td>
                <td className="px-4 py-3">
                  <span className={clsx("badge", statusColors[asset.status] || "badge-info")}>
                    {asset.status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className={clsx("h-full rounded-full", asset.compliance_score >= 80 ? "bg-green-500" : asset.compliance_score >= 60 ? "bg-yellow-500" : "bg-red-500")}
                        style={{ width: `${asset.compliance_score}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-600">{asset.compliance_score.toFixed(0)}%</span>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <span className={clsx("text-xs font-medium", asset.risk_score > 70 ? "text-red-600" : asset.risk_score > 40 ? "text-yellow-600" : "text-green-600")}>
                    {asset.risk_score.toFixed(0)}
                  </span>
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {asset.last_seen ? new Date(asset.last_seen).toLocaleDateString() : "Never"}
                </td>
                <td className="px-4 py-3">
                  <Link to={`/assets/${asset.id}`} className="text-primary-600 hover:underline text-xs">
                    View
                  </Link>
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
