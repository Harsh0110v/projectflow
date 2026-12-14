const API_URL = import.meta.env.VITE_API_URL;

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;

  try {
    response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers,
      signal: options.signal ?? AbortSignal.timeout(120000),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new Error("Request timed out. Please try again.", { cause: error });
    }

    throw new Error("Unable to connect to the server.", { cause: error });
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && headers.has("Authorization")) {
      window.dispatchEvent(new Event("auth:expired"));
    }

    if (typeof data?.detail === "string") {
      throw new Error(data.detail);
    }

    if (response.status === 422) {
      throw new Error("Please check the submitted information.");
    }

    throw new Error(`Request failed (${response.status}).`);
  }

  if (data === null) {
    throw new Error("Invalid server response.");
  }

  return data as T;
}