/**
 * API client — wraps axios with auth token injection, error handling,
 * and typed request/response helpers.
 */
import axios, { AxiosError, AxiosRequestConfig } from "axios";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 60_000,
  headers: { "Content-Type": "application/json" },
});

// Inject access token from localStorage
apiClient.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-refresh on 401
apiClient.interceptors.response.use(
  (res) => res,
  async (err: AxiosError) => {
    const original = err.config as AxiosRequestConfig & { _retry?: boolean };
    if (err.response?.status === 401 && !original._retry) {
      original._retry = true;
      try {
        const refreshToken = localStorage.getItem("refresh_token");
        if (!refreshToken) throw new Error("No refresh token");
        const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: refreshToken });
        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("refresh_token", data.refresh_token);
        if (original.headers) original.headers.Authorization = `Bearer ${data.access_token}`;
        return apiClient(original);
      } catch {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        window.location.href = "/auth/login";
      }
    }
    return Promise.reject(err);
  }
);

export type ApiError = { detail: string; status: number };

export function extractError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    return err.response?.data?.detail || err.message;
  }
  return String(err);
}

// --- Auth ---
export const auth = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    apiClient.post("/auth/register", data).then((r) => r.data),
  login: (data: { email: string; password: string }) =>
    apiClient.post("/auth/login", data).then((r) => r.data),
  me: () => apiClient.get("/auth/me").then((r) => r.data),
  logout: () => apiClient.post("/auth/logout"),
};

// --- Documents ---
export const documents = {
  upload: (file: File, workspaceId: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("workspace_id", workspaceId);
    return apiClient.post("/documents/", form, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  list: (workspaceId: string, page = 1, pageSize = 20, status?: string) =>
    apiClient.get("/documents", { params: { workspace_id: workspaceId, page, page_size: pageSize, status } }).then((r) => r.data),
  get: (id: string) => apiClient.get(`/documents/${id}`).then((r) => r.data),
  delete: (id: string) => apiClient.delete(`/documents/${id}`),
  reprocess: (id: string) => apiClient.post(`/documents/${id}/reprocess`).then((r) => r.data),
  status: (id: string) => apiClient.get(`/documents/${id}/status`).then((r) => r.data),
};

// --- Knowledge Bases ---
export const knowledgeBases = {
  create: (workspaceId: string, data: Record<string, unknown>) =>
    apiClient.post("/knowledge-bases", data, { params: { workspace_id: workspaceId } }).then((r) => r.data),
  list: (workspaceId: string) =>
    apiClient.get("/knowledge-bases", { params: { workspace_id: workspaceId } }).then((r) => r.data),
  get: (id: string) => apiClient.get(`/knowledge-bases/${id}`).then((r) => r.data),
  update: (id: string, data: Record<string, unknown>) =>
    apiClient.patch(`/knowledge-bases/${id}`, data).then((r) => r.data),
  delete: (id: string) => apiClient.delete(`/knowledge-bases/${id}`),
  addDocuments: (id: string, documentIds: string[]) =>
    apiClient.post(`/knowledge-bases/${id}/documents`, { document_ids: documentIds }).then((r) => r.data),
};

// --- Chat ---
export const chat = {
  complete: (data: Record<string, unknown>) =>
    apiClient.post("/chat/completions", data).then((r) => r.data),
  listConversations: (workspaceId: string, page = 1) =>
    apiClient.get("/chat/conversations", { params: { workspace_id: workspaceId, page } }).then((r) => r.data),
  getConversation: (id: string) =>
    apiClient.get(`/chat/conversations/${id}`).then((r) => r.data),
  deleteConversation: (id: string) => apiClient.delete(`/chat/conversations/${id}`),
  feedback: (convId: string, messageId: string, isHelpful: boolean) =>
    apiClient.post(`/chat/conversations/${convId}/feedback`, { message_id: messageId, is_helpful: isHelpful }),
};

// --- Analytics ---
export const analytics = {
  overview: (workspaceId: string) =>
    apiClient.get("/analytics/overview", { params: { workspace_id: workspaceId } }).then((r) => r.data),
  usage: (workspaceId: string, days = 30) =>
    apiClient.get("/analytics/usage", { params: { workspace_id: workspaceId, days } }).then((r) => r.data),
  cost: (workspaceId: string, days = 30) =>
    apiClient.get("/analytics/cost", { params: { workspace_id: workspaceId, days } }).then((r) => r.data),
};

// --- Agents ---
export const agents = {
  listExecutions: (workspaceId: string, page = 1) =>
    apiClient.get("/agents/executions", { params: { workspace_id: workspaceId, page } }).then((r) => r.data),
  getExecution: (id: string) =>
    apiClient.get(`/agents/executions/${id}`).then((r) => r.data),
};
