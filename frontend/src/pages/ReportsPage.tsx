import { useState } from "react";
import { Download, FileText, Shield, Bug } from "lucide-react";
import { reportsApi } from "../api/endpoints";
import toast from "react-hot-toast";

const reports = [
  {
    id: "compliance",
    title: "Compliance Report",
    description: "Asset-level compliance scores, risk ratings, and patch status overview.",
    icon: Shield,
    color: "bg-blue-50 text-blue-600",
    fetch: (fmt: "csv" | "json") => reportsApi.compliance(fmt),
    filename: "compliance_report",
  },
  {
    id: "patch-status",
    title: "Patch Status Report",
    description: "Detailed patch installation status per asset including failure reasons.",
    icon: FileText,
    color: "bg-green-50 text-green-600",
    fetch: (fmt: "csv" | "json") => reportsApi.patchStatus(fmt),
    filename: "patch_status_report",
  },
  {
    id: "vuln-exposure",
    title: "Vulnerability Exposure Report",
    description: "Open CVEs per asset with CVSS scores and exploit availability.",
    icon: Bug,
    color: "bg-red-50 text-red-600",
    fetch: (fmt: "csv" | "json") => reportsApi.vulnerabilityExposure(fmt),
    filename: "vulnerability_report",
  },
];

export default function ReportsPage() {
  const [loading, setLoading] = useState<string | null>(null);

  const handleDownload = async (report: typeof reports[0], format: "csv" | "json") => {
    setLoading(`${report.id}-${format}`);
    try {
      const res = await report.fetch(format);
      const blob = new Blob([res.data], { type: format === "csv" ? "text/csv" : "application/json" });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${report.filename}.${format}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`${report.title} downloaded`);
    } catch {
      toast.error("Failed to download report");
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Reports</h1>
        <p className="text-sm text-gray-500">Export compliance and security reports</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {reports.map((report) => {
          const Icon = report.icon;
          return (
            <div key={report.id} className="card p-6">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-4 ${report.color}`}>
                <Icon className="w-6 h-6" />
              </div>
              <h3 className="font-semibold text-gray-900 mb-2">{report.title}</h3>
              <p className="text-sm text-gray-500 mb-5">{report.description}</p>
              <div className="flex gap-2">
                <button
                  onClick={() => handleDownload(report, "csv")}
                  className="btn-primary flex-1 justify-center"
                  disabled={loading !== null}
                >
                  <Download className="w-4 h-4" />
                  {loading === `${report.id}-csv` ? "Downloading..." : "CSV"}
                </button>
                <button
                  onClick={() => handleDownload(report, "json")}
                  className="btn-secondary flex-1 justify-center"
                  disabled={loading !== null}
                >
                  <Download className="w-4 h-4" />
                  {loading === `${report.id}-json` ? "Downloading..." : "JSON"}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* CIS / Compliance Frameworks */}
      <div className="card p-6">
        <h3 className="font-semibold text-gray-900 mb-3">Compliance Frameworks</h3>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {[
            { name: "CIS Controls v8", score: 78, color: "bg-blue-500" },
            { name: "NIST 800-53", score: 82, color: "bg-green-500" },
            { name: "ISO 27001", score: 71, color: "bg-purple-500" },
          ].map((fw) => (
            <div key={fw.name} className="p-4 bg-gray-50 rounded-lg">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-medium text-gray-800">{fw.name}</span>
                <span className="text-sm font-bold text-gray-900">{fw.score}%</span>
              </div>
              <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                <div className={`h-full ${fw.color} rounded-full`} style={{ width: `${fw.score}%` }} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
