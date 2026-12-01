import type {
  AnalysisJob,
  AnalysisJobCreateRequest,
  AnalysisJobPage,
  AuthLoginRequest,
  AuthRegisterRequest,
  JobAttempt,
  Report,
  VideoAsset,
  VideoPage,
} from "@fish/contracts";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
const TOKEN_STORAGE_KEY = "fish.accessToken";

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** 登录态只在客户端保存 accessToken，权限判断一律由后端做。 */
export function getAccessToken(): string | undefined {
  return globalThis.localStorage?.getItem(TOKEN_STORAGE_KEY) ?? undefined;
}

export function setAccessToken(token: string | undefined) {
  if (token) {
    globalThis.localStorage?.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    globalThis.localStorage?.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(init?.headers);
  if (!(init?.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });

  if (!response.ok) {
    const payload = (await response.json().catch(() => undefined)) as
      | { code?: string; message?: string }
      | undefined;
    throw new ApiError(
      response.status,
      payload?.code ?? "HTTP_ERROR",
      payload?.message ?? `Request failed with status ${response.status}`,
    );
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  register: (input: AuthRegisterRequest) =>
    request<{ user: { id: string; username: string; role: string } }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(input),
    }),
  login: async (input: AuthLoginRequest) => {
    const result = await request<{
      accessToken: string;
      expiresIn: number;
      user: { id: string; username: string; role: string };
    }>("/auth/login", { method: "POST", body: JSON.stringify(input) });
    setAccessToken(result.accessToken);
    return result;
  },
  logout: () => setAccessToken(undefined),
  me: () => request<{ user: { id: string; username: string; role: string } }>("/auth/me"),
  uploadVideo: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<VideoAsset>("/videos", { method: "POST", body: formData });
  },
  listVideos: (page = 1, pageSize = 20) =>
    request<VideoPage>(`/videos?page=${page}&pageSize=${pageSize}`),
  getVideo: (id: string) => request<VideoAsset>(`/videos/${id}`),
  createAnalysisJob: (input: AnalysisJobCreateRequest) =>
    request<AnalysisJob>("/analysis-jobs", { method: "POST", body: JSON.stringify(input) }),
  listAnalysisJobs: (page = 1, pageSize = 20) =>
    request<AnalysisJobPage>(`/analysis-jobs?page=${page}&pageSize=${pageSize}`),
  getAnalysisJob: (id: string) => request<AnalysisJob>(`/analysis-jobs/${id}`),
  listJobAttempts: (id: string) =>
    request<{ items: JobAttempt[] }>(`/analysis-jobs/${id}/attempts`),
  cancelAnalysisJob: (id: string) =>
    request<AnalysisJob>(`/analysis-jobs/${id}/cancel`, { method: "POST" }),
  getReport: (jobId: string) => request<Report>(`/analysis-jobs/${jobId}/report`),
  /**
   * 结果视频需要 Bearer token，<video src> 带不了请求头，所以先取 blob 再播放。
   * MVP 限制：视频会整个读进内存，大文件后续改成短期签名 URL。
   */
  fetchResultVideo: async (jobId: string): Promise<string | undefined> => {
    const token = getAccessToken();
    const response = await fetch(`${API_BASE_URL}/analysis-jobs/${jobId}/result-video`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!response.ok) return undefined;
    const blob = await response.blob();
    return URL.createObjectURL(blob);
  },
};
