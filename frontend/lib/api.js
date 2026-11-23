export async function request(path, { csrf, ...options } = {}) {
  const headers = new Headers(options.headers || {});
  if (csrf) headers.set("X-CSRF-Token", csrf);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers, cache: "no-store" });
  const data = response.headers.get("content-type")?.includes("application/json") ? await response.json() : null;
  if (!response.ok) throw new Error(data?.error || `Request failed (${response.status})`);
  return data;
}

export const adminApi = (resource, options) => request(`/admin-api/${resource}`, options);
