// Thin wrappers around the REST API

async function request(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(`${method} ${url} failed: ${res.status}`);
  return res.status === 204 ? null : res.json();
}

export const listMemos = () => request('GET', '/api/memos');
export const getMemo = (id) => request('GET', `/api/memos/${id}`);
export const getHistory = (id) => request('GET', `/api/memos/${id}/history`);
export const createMemo = (body) => request('POST', '/api/memos', { body });
export const updateMemo = (id, body) => request('PUT', `/api/memos/${id}`, { body });
export const deleteMemo = (id) => request('DELETE', `/api/memos/${id}`);
