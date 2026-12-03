import ui from '../../../config/ui.json';

/** GET /api/obs/<path>. The admin token comes from component state (memory only) and is sent in X-Admin-Token. */
export async function obsGet(token, path, params = {}) {
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value != null && value !== '')).toString();
  const response = await fetch(`/api/obs${path}${query ? `?${query}` : ''}`, { headers: { 'X-Admin-Token': token } });
  if (!response.ok) {
    const error = new Error(response.status === 401 ? ui.obs.token_bad : ui.unavailable);
    error.status = response.status;
    throw error;
  }
  return response.json();
}
