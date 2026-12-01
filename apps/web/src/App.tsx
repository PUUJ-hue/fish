import { useEffect, useState, type ChangeEvent } from "react";
import type { AnalysisJob } from "@fish/contracts";
import { ApiError, apiClient } from "./api/client.js";

type Notice = { kind: "success" | "error"; message: string } | undefined;

const TERMINAL_STATUSES = new Set(["SUCCEEDED", "FAILED", "CANCELLED"]);

/**
 * 最小前端适配：后端已改为 JWT 鉴权，页面先登录再上传，不再用 x-user-id 开发头。
 * 页面结构和样式保持原样，完整页面改造（结果播放、报告页、管理台）属于后续前端 PR。
 */
export function App() {
  const [selectedFile, setSelectedFile] = useState<File>();
  const [videoId, setVideoId] = useState<string>();
  const [jobId, setJobId] = useState<string>();
  const [notice, setNotice] = useState<Notice>();
  const [busy, setBusy] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [currentUser, setCurrentUser] = useState<{ id: string; username: string; role: string }>();
  const [job, setJob] = useState<AnalysisJob>();

  /** 任务提交后轮询真实状态，避免页面写死 QUEUED。终态后停止轮询。 */
  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;

    const tick = async () => {
      try {
        const fresh = await apiClient.getAnalysisJob(jobId);
        if (cancelled) return;
        setJob(fresh);
        if (TERMINAL_STATUSES.has(fresh.status)) clearInterval(timer);
      } catch {
        // 轮询失败不打扰用户，下一次继续尝试。
      }
    };

    const timer = setInterval(() => void tick(), 2000);
    void tick();
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [jobId]);

  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    setSelectedFile(event.target.files?.[0]);
    setNotice(undefined);
  };

  const describe = (error: unknown) => {
    if (error instanceof ApiError) return `${error.code}: ${error.message}`;
    return error instanceof Error ? error.message : "Request failed.";
  };

  const login = async (mode: "login" | "register") => {
    setBusy(true);
    setNotice(undefined);
    try {
      const credentials = { username, password };
      if (mode === "register") {
        await apiClient.register(credentials);
      }
      const session = await apiClient.login(credentials);
      setCurrentUser(session.user);
      setNotice({ kind: "success", message: `Signed in as ${session.user.username}.` });
    } catch (error) {
      setNotice({ kind: "error", message: describe(error) });
    } finally {
      setBusy(false);
    }
  };

  const logout = () => {
    apiClient.logout();
    setCurrentUser(undefined);
    setVideoId(undefined);
    setJobId(undefined);
    setNotice(undefined);
  };

  const submitVideo = async () => {
    if (!selectedFile) {
      setNotice({ kind: "error", message: "Please select a video first." });
      return;
    }

    setBusy(true);
    setNotice(undefined);
    try {
      const video = await apiClient.uploadVideo(selectedFile);
      setVideoId(video.id);
      const created = await apiClient.createAnalysisJob({ videoId: video.id });
      setJobId(created.id);
      setJob(created);
      setNotice({ kind: "success", message: "Video accepted. The analysis job is queued." });
    } catch (error) {
      setNotice({ kind: "error", message: describe(error) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/">Fish Farm Intelligence</a>
        <nav aria-label="Primary navigation">
          <a href="#upload">Upload Video</a>
          <a href="#tasks">Analysis Tasks</a>
          <a href="#reports">Reports</a>
        </nav>
      </header>

      <main>
        <section className="hero" aria-labelledby="page-title">
          <p className="eyebrow">Video analysis workspace</p>
          <h1 id="page-title">Fish farm video intelligence</h1>
          <p className="hero-copy">
            Upload a pond video now. The platform will later connect this job to the Python detection and segmentation service.
          </p>
          <div className="hero-status"><span className="status-dot" /> MVP foundation online</div>
        </section>

        <section className="workspace-grid">
          <article className="panel" id="account">
            <div className="panel-heading">
              <div><p className="eyebrow">00 / Account</p><h2>Sign in</h2></div>
              <span className="badge muted">{currentUser ? currentUser.role : "JWT"}</span>
            </div>
            {currentUser ? (
              <>
                <div className="metric-list">
                  <div><span>User</span><strong>{currentUser.username}</strong></div>
                  <div><span>User ID</span><strong>{currentUser.id}</strong></div>
                </div>
                <button className="primary-button" type="button" onClick={logout}>Sign out</button>
              </>
            ) : (
              <>
                <label className="dropzone" htmlFor="username">
                  <span>Username (3-64 chars)</span>
                  <input id="username" value={username} onChange={(event) => setUsername(event.target.value)} />
                </label>
                <label className="dropzone" htmlFor="password">
                  <span>Password (min 8 chars)</span>
                  <input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                </label>
                <button
                  className="primary-button"
                  type="button"
                  disabled={busy || username.length < 3 || password.length < 8}
                  onClick={() => void login("login")}
                >
                  {busy ? "Signing in…" : "Sign in"}
                </button>
                <button type="button" disabled={busy || username.length < 3 || password.length < 8} onClick={() => void login("register")}>
                  Register then sign in
                </button>
              </>
            )}
          </article>

          <article className="panel" id="upload">
            <div className="panel-heading">
              <div><p className="eyebrow">01 / Input</p><h2>Upload a pond video</h2></div>
              <span className="badge">MP4 · MOV · AVI · MKV</span>
            </div>
            <label className="dropzone" htmlFor="video-file">
              <span className="dropzone-icon">↥</span>
              <strong>{selectedFile?.name ?? "Choose a video file"}</strong>
              <span>Maximum 500 MB in the MVP API</span>
              <input id="video-file" type="file" accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska" onChange={onFileChange} />
            </label>
            <button className="primary-button" type="button" disabled={busy || !currentUser} onClick={submitVideo}>
              {busy ? "Submitting…" : "Submit for analysis"}
            </button>
            {notice && <p className={`notice ${notice.kind}`} role="status">{notice.message}</p>}
          </article>

          <article className="panel" id="tasks">
            <div className="panel-heading"><div><p className="eyebrow">02 / Processing</p><h2>Analysis task</h2></div><span className="badge muted">Async job</span></div>
            <div className="metric-list">
              <div><span>Video asset</span><strong>{videoId ?? "—"}</strong></div>
              <div><span>Task ID</span><strong>{jobId ?? "—"}</strong></div>
              <div><span>Current state</span><strong className="state">{job?.status ?? (jobId ? "QUEUED" : "Not submitted")}</strong></div>
              <div><span>Progress</span><strong>{job ? `${job.progress}%` : "—"}</strong></div>
              <div><span>Stage</span><strong>{job?.progressDetail?.stage ?? "—"}</strong></div>
              <div><span>Attempts</span><strong>{job?.attemptCount ?? "—"}</strong></div>
              <div><span>Model boundary</span><strong>Python service</strong></div>
            </div>
            {job?.failureMessage && <p className="notice error">{job.failureCode}: {job.failureMessage}</p>}
            <p className="panel-note">Status is polled from <code>GET /analysis-jobs/:id</code> every 2s. Jobs stay QUEUED until the Python worker claims them.</p>
          </article>
        </section>

        <section className="report-preview" id="reports">
          <div><p className="eyebrow">03 / Report preview</p><h2>Video report will appear here</h2><p>Processed playback, fish count, health indicators, dead-fish highlighting, and summary metrics belong to the report module.</p></div>
          <div className="report-placeholder"><span>◎</span><strong>Awaiting inference output</strong><small>No model result is fabricated in the frontend.</small></div>
        </section>
      </main>
    </div>
  );
}
