import ui from '../../../config/ui.json';

async function getJson(token, base, path, params) {
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value != null && value !== '')).toString();
  const response = await fetch(`${base}${path}${query ? `?${query}` : ''}`, { headers: { 'X-Admin-Token': token } });
  if (!response.ok) {
    const error = new Error(response.status === 401 ? ui.obs.token_bad : ui.unavailable);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

/** GET /api/obs/<path>. The admin token comes from component state (memory only) and is sent in X-Admin-Token. */
export const obsGet = (token, path, params = {}) => getJson(token, '/api/obs', path, params);

/** GET /api/eval/<path>: the evaluation results, read-only, behind the same token. */
export const evalGet = (token, path, params = {}) => getJson(token, '/api/eval', path, params);
/**
 * GET /api/obs/previews/<id>. The file is fetched with the token header (an <img src> cannot send one), so an image comes back as a blob
 * for an object URL, and a table or text preview as JSON. A 410 means the stored copy is gone: `reason` is 'expired' or 'off'.
 */
export async function obsPreview(token, previewId, variant = 'page') {
  const response = await fetch(`/api/obs/previews/${encodeURIComponent(previewId)}?variant=${variant}`, { headers: { 'X-Admin-Token': token } });
  if (!response.ok) {
    const error = new Error(ui.unavailable);
    error.status = response.status;
    if (response.status === 410) error.reason = (await response.json().catch(() => ({}))).detail;
    throw error;
  }
  return (response.headers.get('content-type') || '').startsWith('image/') ? { kind: 'image', blob: await response.blob() } : { kind: 'data', data: await response.json() };
}
