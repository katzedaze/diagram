const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly statusText: string,
    public readonly body: unknown,
  ) {
    super(`API Error ${status}: ${statusText}`);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, response.statusText, body);
  }
  return response.json() as Promise<T>;
}

function buildUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}

function buildHeaders(customHeaders?: HeadersInit): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-Requested-With": "XMLHttpRequest",
    ...customHeaders,
  };
}

function buildInit(method: string, options?: RequestInit): RequestInit {
  return {
    ...options,
    method,
    credentials: "include" as RequestCredentials,
    headers: buildHeaders(options?.headers as HeadersInit | undefined),
  };
}

async function get<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(buildUrl(path), buildInit("GET", options));
  return handleResponse<T>(response);
}

async function post<T>(
  path: string,
  body?: unknown,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(
    buildUrl(path),
    buildInit("POST", {
      ...options,
      body: body != null ? JSON.stringify(body) : undefined,
    }),
  );
  return handleResponse<T>(response);
}

async function put<T>(
  path: string,
  body?: unknown,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(
    buildUrl(path),
    buildInit("PUT", {
      ...options,
      body: body != null ? JSON.stringify(body) : undefined,
    }),
  );
  return handleResponse<T>(response);
}

async function patch<T>(
  path: string,
  body?: unknown,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(
    buildUrl(path),
    buildInit("PATCH", {
      ...options,
      body: body != null ? JSON.stringify(body) : undefined,
    }),
  );
  return handleResponse<T>(response);
}

async function del<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(buildUrl(path), buildInit("DELETE", options));
  return handleResponse<T>(response);
}

export const api = {
  get,
  post,
  put,
  patch,
  delete: del,
} as const;

export { ApiError };
