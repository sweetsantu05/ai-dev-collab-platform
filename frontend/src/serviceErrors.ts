import { ApiError } from "./api";

/** Keep server internals out of shared notices while retaining useful recovery steps. */
export function serviceErrorMessage(error: unknown, development = import.meta.env.DEV): string {
  const local = development ? " Run python scripts/doctor.py from the checkout root." : "";
  if (error instanceof ApiError) {
    if (error.status === 503) {
      const detail = error.message.toLowerCase();
      if (detail.includes("migration") || detail.includes("database"))
        return "The database is temporarily unavailable. Please retry shortly." + local;
      if (detail.includes("vector") || detail.includes("semantic"))
        return "Semantic search is unavailable in this mode. Keyword search remains available.";
      if (detail.includes("broker") || detail.includes("worker") || detail.includes("background"))
        return "Background processing is unavailable. Please retry when the service recovers." + local;
      if (detail.includes("provider") || detail.includes("credential") || detail.includes("embedding"))
        return "The AI provider is not configured or is temporarily unavailable." + local;
      if (detail.includes("repository") || detail.includes("github"))
        return "The repository integration is unavailable. Please retry shortly.";
      return "This service is temporarily unavailable. Please retry shortly." + local;
    }
    if (error.status >= 500)
      return "The service was interrupted. Please retry shortly." + local;
    return error.message;
  }
  if (error instanceof TypeError)
    return "Cannot reach the application backend. Check your connection and retry." + local;
  return error instanceof Error ? error.message : "The request could not be completed.";
}
