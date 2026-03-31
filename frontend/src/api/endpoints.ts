import api from "./client";

// Auth
export const authApi = {
  login: (email: string, password: string, mfa_code?: string) =>
    api.post("/auth/login", { email, password, mfa_code }),
  logout: () => api.post("/auth/logout"),
  me: () => api.get("/auth/me"),
  changePassword: (current: string, next: string) =>
    api.post("/auth/change-password", { current_password: current, new_password: next }),
};

// Dashboard
export const dashboardApi = {
  getSummary: () => api.get("/dashboard"),
};

// Assets
export const assetsApi = {
  list: (params?: object) => api.get("/assets", { params }),
  get: (id: string) => api.get(`/assets/${id}`),
  create: (data: object) => api.post("/assets", data),
  update: (id: string, data: object) => api.patch(`/assets/${id}`, data),
  delete: (id: string) => api.delete(`/assets/${id}`),
  stats: () => api.get("/assets/stats"),
  scan: (id: string) => api.post(`/assets/${id}/scan`),
};

// Patches
export const patchesApi = {
  list: (params?: object) => api.get("/patches", { params }),
  get: (id: string) => api.get(`/patches/${id}`),
  create: (data: object) => api.post("/patches", data),
  update: (id: string, data: object) => api.patch(`/patches/${id}`, data),
  stats: () => api.get("/patches/stats"),
  sync: () => api.post("/patches/sync"),
  affectedAssets: (id: string) => api.get(`/patches/${id}/affected-assets`),
};

// Vulnerabilities
export const vulnsApi = {
  list: (params?: object) => api.get("/vulnerabilities", { params }),
  get: (id: string) => api.get(`/vulnerabilities/${id}`),
  stats: () => api.get("/vulnerabilities/stats"),
  fetchNvd: (cveId: string) => api.post("/vulnerabilities/fetch-nvd", null, { params: { cve_id: cveId } }),
};

// Deployments
export const deploymentsApi = {
  list: (params?: object) => api.get("/deployments", { params }),
  get: (id: string) => api.get(`/deployments/${id}`),
  create: (data: object) => api.post("/deployments", data),
  update: (id: string, data: object) => api.patch(`/deployments/${id}`, data),
  approve: (id: string, data: { approved: boolean; notes?: string }) =>
    api.post(`/deployments/${id}/approve`, data),
  execute: (id: string) => api.post(`/deployments/${id}/execute`),
  cancel: (id: string) => api.post(`/deployments/${id}/cancel`),
  pendingApprovals: () => api.get("/deployments/pending-approvals"),
};

// Reports
export const reportsApi = {
  compliance: (format: "csv" | "json" = "csv") =>
    api.get("/reports/compliance", { params: { format }, responseType: "blob" }),
  patchStatus: (format: "csv" | "json" = "csv") =>
    api.get("/reports/patch-status", { params: { format }, responseType: "blob" }),
  vulnerabilityExposure: (format: "csv" | "json" = "csv") =>
    api.get("/reports/vulnerability-exposure", { params: { format }, responseType: "blob" }),
};

// Users
export const usersApi = {
  list: (params?: object) => api.get("/users", { params }),
  get: (id: string) => api.get(`/users/${id}`),
  create: (data: object) => api.post("/users", data),
  update: (id: string, data: object) => api.patch(`/users/${id}`, data),
  delete: (id: string) => api.delete(`/users/${id}`),
  roles: () => api.get("/users/roles/list"),
};

// Audit
export const auditApi = {
  list: (params?: object) => api.get("/audit", { params }),
};
