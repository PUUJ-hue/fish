import type {
  AnalysisJob,
  AnalysisJobCreateRequest,
  AuthLoginRequest,
  AuthRegisterRequest,
  VideoAsset,
} from "@fish/contracts";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const payload = (await response.json().catch(() => undefined)) as { message?: string } | undefined;
    throw new Error(payload?.message ?? `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  register: (input: AuthRegisterRequest) =>
    request<{ user: { id: string; username: string; role: string } }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(input),
    }),
  login: (input: AuthLoginRequest) =>
    request<{ accessToken: string; user: { id: string; username: string; role: string } }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(input),
    }),
  uploadVideo: (file: File, userId = "demo-user") => {
    const formData = new FormData();
    formData.append("file", file);
    return request<VideoAsset>("/videos", {
      method: "POST",
      headers: { "x-user-id": userId },
      body: formData,
    });
  },
  createAnalysisJob: (input: AnalysisJobCreateRequest, userId = "demo-user") =>
    request<AnalysisJob>("/analysis-jobs", {
      method: "POST",
      headers: { "x-user-id": userId },
      body: JSON.stringify(input),
    }),
  getAnalysisJob: (id: string, userId = "demo-user") =>
    request<AnalysisJob>(`/analysis-jobs/${id}`, {
      headers: { "x-user-id": userId },
    }),
};
