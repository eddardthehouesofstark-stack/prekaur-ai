export const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export type Category = { name: string; confidence: number | null };
export type Result = { id: string; decision: 'safe'|'review'|'unsafe'; categories: Category[]; explanation: string; model_version: string; processing_time_ms: number; status: string };
export type Post = { id: string; caption: string; media_url: string | null; media_type: string | null; created_at: string; result: Result; likes: number; liked: boolean; comments: number };
export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(API + path, { ...options, cache: 'no-store' });
  if (!res.ok) {
    let detail = 'The service could not complete the request.';
    try { const body = await res.json(); if (typeof body.detail === 'string') detail = body.detail; } catch {}
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}
export function json(data: unknown): RequestInit { return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }; }
