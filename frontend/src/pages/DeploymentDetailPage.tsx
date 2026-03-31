import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, Play, CheckCircle, XCircle, Ban } from "lucide-react";
import { deploymentsApi } from "../api/endpoints";
import { clsx } from "clsx";
import toast from "react-hot-toast";

export default function DeploymentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data: deployment, isLoading } = useQuery({
    queryKey: ["deployment", id],
    queryFn: () => deploymentsApi.get(id!).then((r) => r.data),
    refetchInterval: 10_000,
  });

  const approveMutation = useMutation({
    mutationFn: (approved: boolean) => deploymentsApi.approve(id!, { approved }),
    onSuccess: () => { toast.success("Decision recorded"); qc.invalidateQueries({ queryKey: ["deployment", id] }); },
  });

  const executeMutation = useMutation({
    mutationFn: () => deploymentsApi.execute(id!),
    onSuccess: () => { toast.success("Deployment started"); qc.invalidateQueries({ queryKey: ["deployment", id] }); },
  });

  const cancelMutation = useMutation({
    mutationFn: () => deploymentsApi.cancel(id!),
    onSuccess: () => { toast.success("Deployment cancelled"); qc.invalidateQueries({ queryKey: ["deployment", id] }); },
  });

  if (isLoading) return <div className="animate-pulse space-y-4"><div className="h-40 bg-gray-200 rounded-xl" /></div>;
  if (!deployment) return <div>Deployment not found</div>;

  const progress = deployment.total_assets > 0
    ? Math.round((deployment.success_count + deployment.failed_count) / deployment.total_assets * 100)
    : 0;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-4">
        <Link to="/deployments" className="btn-secondary py-1.5"><ArrowLeft className="w-4 h-4" /> Back</Link>
        <h1 className="flex-1 text-2xl font-bold text-gray-900">{deployment.name}</h1>
        <div className="flex gap-2">
          {deployment.status === "pending_approval" && (
            <>
              <button onClick={() => approveMutation.mutate(true)} className="btn-primary" disabled={approveMutation.isPending}>
                <CheckCircle className="w-4 h-4" /> Approve
              </button>
              <button onClick={() => approveMutation.mutate(false)} className="btn-danger" disabled={approveMutation.isPending}>
                <XCircle className="w-4 h-4" /> Reject
              </button>
            </>
          )}
          {["scheduled", "approved"].includes(deployment.status) && (
            <button onClick={() => executeMutation.mutate()} className="btn-primary" disabled={executeMutation.isPending}>
              <Play className="w-4 h-4" /> Execute Now
            </button>
          )}
          {["draft", "pending_approval", "scheduled"].includes(deployment.status) && (
            <button onClick={() => cancelMutation.mutate()} className="btn-secondary" disabled={cancelMutation.isPending}>
              <Ban className="w-4 h-4" /> Cancel
            </button>
          )}
        </div>
      </div>

      {/* Progress */}
      {["in_progress", "completed", "partially_completed", "failed"].includes(deployment.status) && (
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-3">Deployment Progress</h3>
          <div className="space-y-3">
            <div className="flex justify-between text-sm text-gray-600">
              <span>{deployment.success_count + deployment.failed_count} / {deployment.total_assets} assets processed</span>
              <span>{progress}%</span>
            </div>
            <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={clsx("h-full rounded-full transition-all", deployment.failed_count > 0 ? "bg-orange-500" : "bg-green-500")}
                style={{ width: `${progress}%` }}
              />
            </div>
            <div className="flex gap-6 text-sm">
              <span className="text-green-600 font-medium">{deployment.success_count} succeeded</span>
              <span className="text-red-600 font-medium">{deployment.failed_count} failed</span>
              <span className="text-gray-400">{deployment.pending_count} pending</span>
            </div>
          </div>
        </div>
      )}

      {/* Details */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Configuration</h3>
          <dl className="space-y-3 text-sm">
            {[
              ["Status", deployment.status.replace(/_/g, " ")],
              ["Phase", deployment.phase],
              ["Reboot Policy", deployment.reboot_policy.replace(/_/g, " ")],
              ["Rollback Enabled", deployment.rollback_enabled ? "Yes" : "No"],
              ["Requires Approval", deployment.requires_approval ? "Yes" : "No"],
              ["Scheduled At", deployment.scheduled_at ? new Date(deployment.scheduled_at).toLocaleString() : "—"],
              ["Started At", deployment.started_at ? new Date(deployment.started_at).toLocaleString() : "—"],
              ["Completed At", deployment.completed_at ? new Date(deployment.completed_at).toLocaleString() : "—"],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between">
                <dt className="text-gray-500">{label}</dt>
                <dd className="font-medium text-gray-900 capitalize">{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Approval</h3>
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Approved By</dt>
              <dd className="font-medium">{deployment.approved_by || "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Approved At</dt>
              <dd className="font-medium">{deployment.approved_at ? new Date(deployment.approved_at).toLocaleString() : "—"}</dd>
            </div>
          </dl>
          {deployment.description && (
            <div className="mt-4 p-3 bg-gray-50 rounded-lg text-sm text-gray-600">
              {deployment.description}
            </div>
          )}
        </div>
      </div>

      {/* Results */}
      {deployment.results?.length > 0 && (
        <div className="card p-5">
          <h3 className="font-semibold text-gray-900 mb-4">Deployment Results</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-xs text-gray-500 uppercase border-b">
                <tr>
                  <th className="text-left py-2 px-3">Asset</th>
                  <th className="text-left py-2 px-3">Status</th>
                  <th className="text-left py-2 px-3">Exit Code</th>
                  <th className="text-left py-2 px-3">Duration</th>
                  <th className="text-left py-2 px-3">Error</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {deployment.results.map((r: any) => (
                  <tr key={r.id}>
                    <td className="py-2 px-3 font-mono text-xs">{r.asset_id}</td>
                    <td className="py-2 px-3">
                      <span className={clsx("badge", r.status === "success" ? "badge-success" : r.status === "failed" ? "badge-critical" : "badge-info")}>
                        {r.status}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-gray-500">{r.exit_code ?? "—"}</td>
                    <td className="py-2 px-3 text-gray-500 text-xs">
                      {r.started_at && r.completed_at
                        ? `${Math.round((new Date(r.completed_at).getTime() - new Date(r.started_at).getTime()) / 1000)}s`
                        : "—"}
                    </td>
                    <td className="py-2 px-3 text-red-500 text-xs max-w-xs truncate">{r.error_message || "—"}</td>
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
