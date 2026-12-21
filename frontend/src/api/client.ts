export const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let r: Response;
  try {
    r = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
      ...init,
    });
  } catch {
    throw new Error('无法连接后端服务（请确认后端已在 7301 端口启动）');
  }
  if (!r.ok) {
    let body = `Request failed (${r.status})`;
    try {
      body = (await r.json()).detail || body;
    } catch {}
    throw new Error(body);
  }
  return r.json() as Promise<T>;
}

export const checkBackendHealth = () =>
  api<{ status: string; version: string }>('/health');
