import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { auditApi } from "../api/endpoints";
import Pagination from "../components/ui/Pagination";
import { clsx } from "clsx";

const actionColors: Record<string, string> = {
  LOGIN: "bg-green-100 text-green-700",
  LOGIN_FAILED: "bg-red-100 text-red-700",
  LOGOUT: "bg-gray-100 text-gray-600",
  CREATE: "bg-blue-100 text-blue-700",
  UPDATE: "bg-yellow-100 text-yellow-700",
  DELETE: "bg-red-100 text-red-700",
  DEPLOY: "bg-purple-100 text-purple-700",
};

export default function AuditPage() {
  const [page, setPage] = useState(1);
  const [resourceType, setResourceType] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["audit", page, resourceType],
    queryFn: () => auditApi.list({ page, page_size: 30, resource_type: resourceType || undefined }).then((r) => r.data),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Audit Logs</h1>
        <p className="text-sm text-gray-500">Immutable record of all system actions</p>
      </div>

      <div className="card p-4 flex items-center gap-3">
        <select className="input w-48" value={resourceType} onChange={(e) => { setResourceType(e.target.value); setPage(1); }}>
          <option value="">All Resources</option>
          {["auth", "asset", "patch", "vulnerability", "deployment", "user"].map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {["Timestamp", "User", "Action", "Resource", "Status", "IP"].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading && <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>}
            {data?.items.map((log: any) => (
              <tr key={log.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-xs text-gray-400">{new Date(log.timestamp).toLocaleString()}</td>
                <td className="px-4 py-3 text-xs text-gray-600">{log.user_id?.slice(0, 8) || "system"}</td>
                <td className="px-4 py-3">
                  <span className={clsx("badge text-xs", actionColors[log.action] || "badge-info")}>{log.action}</span>
                </td>
                <td className="px-4 py-3 text-xs text-gray-600">
                  {log.resource_type}{log.resource_name ? ` / ${log.resource_name}` : ""}
                </td>
                <td className="px-4 py-3">
                  <span className={clsx("badge text-xs", log.status === "success" ? "badge-success" : "badge-critical")}>
                    {log.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs text-gray-400">{log.ip_address || "—"}</td>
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
