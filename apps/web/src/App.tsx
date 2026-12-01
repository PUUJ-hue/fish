import { useEffect, useState, type ChangeEvent } from "react";
import type { AnalysisJob } from "@fish/contracts";
import { ApiError, apiClient } from "./api/client.js";
import { StatusPill, TaskList } from "./components/TaskList.js";
import { TaskDetail } from "./components/TaskDetail.js";

type Notice = { kind: "success" | "error"; message: string } | undefined;
type View = "workspace" | "tasks" | "detail";

const TERMINAL_STATUSES = new Set(["SUCCEEDED", "FAILED", "CANCELLED"]);

export function App() {
  // 会话
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [currentUser, setCurrentUser] = useState<{ id: string; username: string; role: string }>();
  const [view, setView] = useState<View>("workspace");

  // 上传与当前任务
  const [selectedFile, setSelectedFile] = useState<File>();
  const [videoId, setVideoId] = useState<string>();
  const [jobId, setJobId] = useState<string>();
  const [job, setJob] = useState<AnalysisJob>();
  const [notice, setNotice] = useState<Notice>();
  const [busy, setBusy] = useState(false);

  // 任务列表与详情
  const [jobs, setJobs] = useState<AnalysisJob[]>([]);
  const [total, setTotal] = useState(0);
  const [listBusy, setListBusy] = useState(false);
  const [detailJobId, setDetailJobId] = useState<string>();

  function describe(error: unknown) {
    if (error instanceof ApiError) return `${error.code}: ${error.message}`;
    return error instanceof Error ? error.message : "Request failed.";
  }

  async function loadJobs() {
    setListBusy(true);
    try {
      const page = await apiClient.listAnalysisJobs(1, 20);
      setJobs(page.items);
      setTotal(page.total);
    } catch (error) {
      setNotice({ kind: "error", message: describe(error) });
    } finally {
      setListBusy(false);
    }
  }

  /** 提交后的任务每 2 秒拉一次真实状态，进入终态停止。 */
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
        // 轮询失败静默重试，不打扰用户。
      }
    };

    const timer = setInterval(() => void tick(), 2000);
    void tick();
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [jobId]);

  // 进入任务视图时刷新列表。
  useEffect(() => {
    if (view === "tasks" && currentUser) void loadJobs();
  }, [view, currentUser]);

  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    setSelectedFile(event.target.files?.[0]);
    setNotice(undefined);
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
    setJob(undefined);
    setJobs([]);
    setNotice(undefined);
    setView("workspace");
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

  const openDetail = (id: string) => {
    setDetailJobId(id);
    setView("detail");
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/">Fish Farm Intelligence</a>
        <nav aria-label="Primary navigation">
          <a
            href="#upload"
            onClick={(event) => {
              event.preventDefault();
              setView("workspace");
            }}
          >
            Upload Video
          </a>
          <a
            href="#tasks"
            onClick={(event) => {
              event.preventDefault();
              setView("tasks");
            }}
          >
            Analysis Tasks
          </a>
          <a
            href="#reports"
            onClick={(event) => {
              event.preventDefault();
              setView("tasks");
              setNotice({ kind: "success", message: "打开任务详情即可查看报告。" });
            }}
          >
            Reports
          </a>
        </nav>
      </header>

      <main>
        <section className="hero" aria-labelledby="page-title">
          <p className="eyebrow">Video analysis workspace</p>
          <h1 id="page-title">Fish farm video intelligence</h1>
          <p className="hero-copy">
            Upload a pond video, queue a job, and read the structured report the Python worker produces.
          </p>
          <div className="hero-status">
            <span className="status-dot" />
            {currentUser ? `${currentUser.username} · ${currentUser.role}` : "Not signed in"}
          </div>
        </section>

        {view === "workspace" && (
          <>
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
                      <div><span>User ID</span><strong className="mono">{currentUser.id}</strong></div>
                    </div>
                    <button className="primary-button" type="button" onClick={logout}>Sign out</button>
                  </>
                ) : (
                  <>
                    <label className="field" htmlFor="username">
                      <span>Username (3-64 chars)</span>
                      <input id="username" value={username} onChange={(event) => setUsername(event.target.value)} />
                    </label>
                    <label className="field" htmlFor="password">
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
                    <button
                      className="ghost-button"
                      type="button"
                      disabled={busy || username.length < 3 || password.length < 8}
                      onClick={() => void login("register")}
                    >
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
                  <input
                    id="video-file"
                    type="file"
                    accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska"
                    onChange={onFileChange}
                  />
                </label>
                <button
                  className="primary-button"
                  type="button"
                  disabled={busy || !currentUser}
                  onClick={submitVideo}
                >
                  {busy ? "Submitting…" : "Submit for analysis"}
                </button>
                {notice && <p className={`notice ${notice.kind}`} role="status">{notice.message}</p>}
              </article>

              <article className="panel" id="current-task">
                <div className="panel-heading">
                  <div><p className="eyebrow">02 / Processing</p><h2>Current task</h2></div>
                  <span className="badge muted">Async job</span>
                </div>
                <div className="metric-list">
                  <div><span>Video asset</span><strong className="mono">{videoId ?? "—"}</strong></div>
                  <div><span>Task ID</span><strong className="mono">{jobId ?? "—"}</strong></div>
                  <div><span>State</span><strong>{job ? <StatusPill status={job.status} /> : "Not submitted"}</strong></div>
                  <div><span>Progress</span><strong>{job ? `${job.progress}%` : "—"}</strong></div>
                  <div><span>Stage</span><strong>{job?.progressDetail?.stage ?? "—"}</strong></div>
                  <div><span>Attempts</span><strong>{job?.attemptCount ?? "—"}</strong></div>
                </div>
                {job?.failureMessage && <p className="notice error">{job.failureCode}: {job.failureMessage}</p>}
                {jobId && (
                  <button className="ghost-button" type="button" onClick={() => openDetail(jobId)}>
                    查看任务详情与报告
                  </button>
                )}
                <p className="panel-note">
                  状态来自 <code>GET /analysis-jobs/:id</code>，每 2 秒轮询一次；没有 worker 领取时任务会一直停在 QUEUED。
                </p>
              </article>
            </section>

            <section className="report-preview">
              <div>
                <p className="eyebrow">03 / Reports</p>
                <h2>结构化报告</h2>
                <p>数量、种类、大小口径、健康状态和风险时间段由 worker 写入，前端只展示后端返回的字段。</p>
              </div>
              <div className="report-placeholder">
                <span>◎</span>
                <strong>{jobs.length > 0 ? `${jobs.length} 个任务可查看` : "还没有任务"}</strong>
                <small>点击导航 Analysis Tasks 查看列表</small>
              </div>
            </section>
          </>
        )}

        {view === "tasks" && (
          <TaskList
            jobs={jobs}
            total={total}
            loading={listBusy}
            onSelect={(selected) => openDetail(selected.id)}
            onRefresh={() => void loadJobs()}
          />
        )}

        {view === "detail" && detailJobId && (
          <TaskDetail jobId={detailJobId} onBack={() => setView("tasks")} />
        )}
      </main>
    </div>
  );
}
