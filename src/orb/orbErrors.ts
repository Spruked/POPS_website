const internalResponsePattern = /<!doctype|<html\b|<body\b|<pre\b|cloudflare|bad gateway|502|stack trace|traceback|uvicorn|fastapi/i;

export function cleanOrbError(raw: unknown, fallback: string) {
  const message = String(raw ?? '').replace(/\s+/g, ' ').trim();
  if (!message || internalResponsePattern.test(message)) return fallback;
  return message.length > 240 ? `${message.slice(0, 237)}...` : message;
}

export async function readOrbJson<T>(response: Response, fallback: string): Promise<T> {
  const text = await response.text();
  let payload: unknown = null;
  try { payload = text ? JSON.parse(text) : null; } catch { /* handled as a user-safe transport error below */ }
  if (!response.ok) {
    const detail = payload && typeof payload === 'object' ? (payload as { detail?: unknown; message?: unknown }).detail ?? (payload as { message?: unknown }).message : text;
    throw new Error(cleanOrbError(detail, fallback));
  }
  if (payload === null) throw new Error(fallback);
  return payload as T;
}
