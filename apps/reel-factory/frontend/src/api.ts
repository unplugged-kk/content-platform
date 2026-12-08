const API_BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => request<any>('/overview'),
  listWorkspaces: () => request<any[]>('/workspaces'),
  createWorkspace: (name: string, slug: string) =>
    request<any>('/workspaces', { method: 'POST', body: JSON.stringify({ name, slug }) }),
  listIdeas: () => request<any[]>('/ideas'),
  createIdea: (payload: any) =>
    request<any>('/ideas', { method: 'POST', body: JSON.stringify(payload) }),
  getStudio: (ideaId: string) => request<any>(`/ideas/${ideaId}/studio`),
  runPipeline: (ideaId: string, renderer = 'ffmpeg') =>
    request<any>(`/ideas/${ideaId}/run`, {
      method: 'POST',
      body: JSON.stringify({ renderer, auto_render: true }),
    }),
  updateScript: (ideaId: string, payload: any) =>
    request<any>(`/ideas/${ideaId}/script`, { method: 'PUT', body: JSON.stringify(payload) }),
  listWorkflows: () => request<any[]>('/workflows'),
  getApprovalQueue: () => request<any[]>('/approvals/queue'),
  submitApproval: (ideaId: string, payload: any) =>
    request<any>(`/ideas/${ideaId}/approvals`, { method: 'POST', body: JSON.stringify(payload) }),
  publishReel: (ideaId: string, payload: any) =>
    request<any>(`/ideas/${ideaId}/publish`, { method: 'POST', body: JSON.stringify(payload) }),
  getAnalyticsSummary: () => request<any>('/analytics/summary'),
  getIntegrations: () => request<any>('/integrations/status'),
  getSkills: () => request<any>('/skills'),
};
