import { useQuery, useMutation } from "@tanstack/react-query";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, Scan, Monitor } from "lucide-react";
import { assetsApi } from "../api/endpoints";
import toast from "react-hot-toast";
import { clsx } from "clsx";

export default function AssetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data: asset, isLoading } = useQuery({
    queryKey: ["asset", id],
    queryFn: () => assetsApi.get(id!).then((r) => r.data),
  });

  const scanMutation = useMutation({
    mutationFn: () => assetsApi.scan(id!),
    onSuccess: () => toast.success("Scan triggered"),
    onError: () => toast.error("Failed to trigger scan"),
  });

  if (isLoading) return <div className="animate-pulse space-y-4"><div className="h-40 bg-gray-200 rounded-xl" /></div>;
  if (!asset) return <div>Asset not found</div>;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-4">
        <Link to="/assets" className="btn-secondary py-1.5"><ArrowLeft className="w-4 h-4" /> Back</Link>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Monitor className="w-6 h-6 text-primary-600" />
            {asset.hostname}
          </h1>
          <p className="text-sm text-gray-500">{asset.ip_address} · {asset.os_name}</p>
        </div>
        <button onClick={() => scanMutation.mutate()} className="btn-primary" disabled={scanMutation.isPending}>
          <Scan className="w-4 h-4" /> {scanMutation.isPending ? "Scanning..." : "Trigger Scan"}
        </button>
      </div>

      {/* Info Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">System Information</h3>
          <dl className="space-y-3 text-sm">
            {[
              ["Hostname", asset.hostname],
              ["IP Address", asset.ip_address],
              ["FQDN", asset.fqdn || "—"],
              ["MAC Address", asset.mac_address || "—"],
              ["OS", asset.os_name || asset.os_type],
              ["OS Version", asset.os_version || "—"],
              ["Architecture", asset.architecture || "—"],
              ["CPU", asset.cpu || "—"],
              ["RAM", asset.ram_gb ? `${asset.ram_gb} GB` : "—"],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between">
                <dt className="text-gray-500">{label}</dt>
                <dd className="font-medium text-gray-900">{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Management</h3>
          <dl className="space-y-3 text-sm">
            {[
              ["Department", asset.department || "—"],
              ["Location", asset.location || "—"],
              ["Owner", asset.owner || "—"],
              ["Environment", asset.environment || "—"],
              ["Criticality", asset.criticality],
              ["Agent Installed", asset.agent_installed ? "Yes" : "No"],
              ["Agent Version", asset.agent_version || "—"],
              ["Status", asset.status],
              ["Last Scanned", asset.last_scanned ? new Date(asset.last_scanned).toLocaleString() : "Never"],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between">
                <dt className="text-gray-500">{label}</dt>
                <dd className="font-medium text-gray-900">{value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      {/* Compliance & Risk */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-3">Compliance Score</h3>
          <div className="flex items-center gap-4">
            <div className="w-24 h-24 relative">
              <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
                <circle cx="18" cy="18" r="15.9" fill="none" stroke="#e5e7eb" strokeWidth="3" />
                <circle
                  cx="18" cy="18" r="15.9" fill="none"
                  stroke={asset.compliance_score >= 80 ? "#22c55e" : asset.compliance_score >= 60 ? "#f59e0b" : "#ef4444"}
                  strokeWidth="3"
                  strokeDasharray={`${asset.compliance_score} ${100 - asset.compliance_score}`}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute inset-0 flex items-center justify-center text-lg font-bold">
                {asset.compliance_score.toFixed(0)}%
              </div>
            </div>
            <div>
              <p className="text-sm text-gray-500">Risk Score</p>
              <p className={clsx("text-2xl font-bold", asset.risk_score > 70 ? "text-red-600" : asset.risk_score > 40 ? "text-yellow-600" : "text-green-600")}>
                {asset.risk_score.toFixed(0)}
              </p>
            </div>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-3">Tags</h3>
          {asset.tags?.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {asset.tags.map((tag: any) => (
                <span key={tag.key} className="badge badge-info">{tag.key}: {tag.value}</span>
              ))}
            </div>
          ) : (
            <p className="text-sm text-gray-400">No tags assigned</p>
          )}
        </div>
      </div>

      {/* Installed Software */}
      {asset.software?.length > 0 && (
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Installed Software ({asset.software.length})</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-xs text-gray-500 uppercase border-b">
                <tr>
                  <th className="text-left py-2 px-3">Name</th>
                  <th className="text-left py-2 px-3">Version</th>
                  <th className="text-left py-2 px-3">Vendor</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {asset.software.map((s: any) => (
                  <tr key={s.id}>
                    <td className="py-2 px-3 font-medium">{s.name}</td>
                    <td className="py-2 px-3 text-gray-500">{s.version || "—"}</td>
                    <td className="py-2 px-3 text-gray-500">{s.vendor || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
