import axios from "axios";

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as any;
    const message =
      data?.error?.message ||
      (typeof data?.detail === "string" ? data.detail : data?.detail?.[0]?.msg) ||
      (typeof data?.message === "string" ? data.message : undefined);

    if (message) return message;

    if (error.response) {
      return `${fallback} (HTTP ${error.response.status})`;
    }

    if (error.request) {
      return `${fallback}. Check your connection and API URL.`;
    }
  }

  if (error instanceof Error && error.message) return error.message;
  return fallback;
}
