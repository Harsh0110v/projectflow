const API_URL = import.meta.env.VITE_API_URL;

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);

  if (options.body) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;

  try {
    response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers
    });
  } catch {
    throw new Error(
      "Unable to connect to the server. Please try again."
    );
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (typeof data?.detail === "string") {
      throw new Error(data.detail);
    }

    if (response.status === 422) {
      throw new Error(
        "Please check the information you entered."
      );
    }

    throw new Error(
      `Request failed with status ${response.status}.`
    );
  }

  if (data === null) {
    throw new Error("Invalid response from the server.");
  }

  return data as T;
}