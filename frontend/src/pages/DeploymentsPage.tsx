import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Plus, Clock, CheckCircle, XCircle, Rocket } from "lucide-react";
import { deploymentsApi } from "../api/endpoints";
import Pagination from "../components/ui/Pagination";
import { clsx } from "clsx";

const statusColors: Record<string, string> = {
  draft: "bg-gray-100 text-gray-600",
  pending_approval: "bg-yellow-100 text-yellow-700",
  approved: "bg-blue-100 text-blue-700",
  scheduled: "bg-blue-100 text-blue-700",
  in_progress: "bg-purple-100 text-purple-700",
  completed: "bg-green-100 text-green-700",
  partially_completed: "bg-orange-100 text-orange-700",
  failed: "bg-red-100 text-red-700",
  rolled_back: "bg-gray-100 text-gray-600",
  cancelled: "bg-gray-100 text-gray-600",
  rejected: "bg-red-100 text-red-700",
};

export default function DeploymentsPage() {
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["deployments", page, status],
    queryFn: () => deploymentsApi.list({ page, page_size: 20, status: status || undefined }).then((r) => r.data),
  });

  const { data: pending } = useQuery({
    queryKey: ["pending-approvals"],
    queryFn: () => deploymentsApi.pendingApprovals().then((r) => r.data),
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Deployments</h1>
          <p className="text-sm text-gray-500">Manage patch deployment lifecycle</p>
        </div>
        <button className="btn-primary"><Plus className="w-4 h-4" /> New Deployment</button>
      </div>

      {/* Pending approvals banner */}
      {pending && pending.length > 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-center gap-3">
          <Clock className="w-5 h-5 text-yellow-600 flex-shrink-0" />
          <div>
            <p className="font-medium text-yellow-800">{pending.length} deployment(s) pending approval</p>
            <p className="text-sm text-yellow-600">Review and approve or reject scheduled deployments</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="card p-4 flex items-center gap-3">
        <select className="input w-48" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">All Statuses</option>
          {["draft", "pending_approval", "scheduled", "in_progress", "completed", "failed", "cancelled"].map((s) => (
            <option key={s} value={s}>{s.replace("_", " ")}</option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {["Name", "Status", "Phase", "Assets", "Success", "Failed", "Scheduled", "Created", ""].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading && <tr><td colSpan={9} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>}
            {!isLoading && data?.items.length === 0 && (
              <tr><td colSpan={9} className="px-4 py-8 text-center text-gray-400">No deployments found</td></tr>
            )}
            {data?.items.map((d: any) => (
              <tr key={d.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <Rocket className="w-4 h-4 text-gray-400 flex-shrink-0" />
                    <Link to={`/deployments/${d.id}`} className="font-medium text-primary-600 hover:underline">
                      {d.name}
                    </Link>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <span className={clsx("badge", statusColors[d.status] || "badge-info")}>
                    {d.status.replace("_", " ")}
                  </span>
                </td>
                <td className="px-4 py-3 text-gray-500 capitalize">{d.phase}</td>
                <td className="px-4 py-3 text-gray-600">{d.total_assets}</td>
                <td className="px-4 py-3">
                  <span className="text-green-600 font-medium">{d.success_count}</span>
                </td>
                <td className="px-4 py-3">
                  <span className="text-red-600 font-medium">{d.failed_count}</span>
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {d.scheduled_at ? new Date(d.scheduled_at).toLocaleString() : "—"}
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {new Date(d.created_at).toLocaleDateString()}
                </td>
                <td className="px-4 py-3">
                  <Link to={`/deployments/${d.id}`} className="text-primary-600 hover:underline text-xs">View</Link>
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
