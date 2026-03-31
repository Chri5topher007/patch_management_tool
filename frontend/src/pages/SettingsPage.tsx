import { Settings, Bell, Shield, Database, Plug } from "lucide-react";

const sections = [
  {
    icon: Bell,
    title: "Notifications",
    description: "Configure email, Slack, and webhook notifications",
    fields: [
      { label: "SMTP Host", type: "text", placeholder: "smtp.gmail.com" },
      { label: "SMTP Port", type: "number", placeholder: "587" },
      { label: "Slack Webhook URL", type: "url", placeholder: "https://hooks.slack.com/..." },
    ],
  },
  {
    icon: Shield,
    title: "Compliance Policies",
    description: "Define patch SLA requirements and compliance thresholds",
    fields: [
      { label: "Critical Patch SLA (days)", type: "number", placeholder: "7" },
      { label: "High Patch SLA (days)", type: "number", placeholder: "14" },
      { label: "Compliance Score Threshold (%)", type: "number", placeholder: "80" },
    ],
  },
  {
    icon: Database,
    title: "Patch Sources",
    description: "Configure vendor patch feed settings",
    fields: [
      { label: "NVD API Key", type: "password", placeholder: "••••••••" },
      { label: "Microsoft WSUS Server", type: "url", placeholder: "http://wsus.internal" },
    ],
  },
  {
    icon: Plug,
    title: "Integrations",
    description: "SIEM, ITSM, and cloud platform integrations",
    fields: [
      { label: "Splunk HEC URL", type: "url", placeholder: "https://splunk.internal:8088" },
      { label: "ServiceNow Instance URL", type: "url", placeholder: "https://company.service-now.com" },
      { label: "Jira Project Key", type: "text", placeholder: "OPS" },
    ],
  },
];

export default function SettingsPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-sm text-gray-500">System configuration and integrations</p>
      </div>

      <div className="space-y-5">
        {sections.map((section) => {
          const Icon = section.icon;
          return (
            <div key={section.title} className="card p-6">
              <div className="flex items-center gap-3 mb-5">
                <div className="p-2 bg-primary-50 rounded-lg">
                  <Icon className="w-5 h-5 text-primary-600" />
                </div>
                <div>
                  <h3 className="font-semibold text-gray-900">{section.title}</h3>
                  <p className="text-sm text-gray-500">{section.description}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {section.fields.map((field) => (
                  <div key={field.label}>
                    <label className="block text-sm font-medium text-gray-700 mb-1">{field.label}</label>
                    <input
                      type={field.type}
                      className="input"
                      placeholder={field.placeholder}
                    />
                  </div>
                ))}
              </div>
              <div className="mt-4 flex justify-end">
                <button className="btn-primary">Save {section.title}</button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
