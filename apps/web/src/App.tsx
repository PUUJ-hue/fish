import { useState, type ChangeEvent } from "react";
import { apiClient } from "./api/client.js";

type Notice = { kind: "success" | "error"; message: string } | undefined;

export function App() {
  const [selectedFile, setSelectedFile] = useState<File>();
  const [videoId, setVideoId] = useState<string>();
  const [jobId, setJobId] = useState<string>();
  const [notice, setNotice] = useState<Notice>();
  const [busy, setBusy] = useState(false);

  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    setSelectedFile(event.target.files?.[0]);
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
      const job = await apiClient.createAnalysisJob({ videoId: video.id });
      setJobId(job.id);
      setNotice({ kind: "success", message: "Video accepted. The analysis job is queued." });
    } catch (error) {
      setNotice({ kind: "error", message: error instanceof Error ? error.message : "Upload failed." });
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
            <button className="primary-button" type="button" disabled={busy} onClick={submitVideo}>
              {busy ? "Submitting…" : "Submit for analysis"}
            </button>
            {notice && <p className={`notice ${notice.kind}`} role="status">{notice.message}</p>}
          </article>

          <article className="panel" id="tasks">
            <div className="panel-heading"><div><p className="eyebrow">02 / Processing</p><h2>Analysis task</h2></div><span className="badge muted">Async job</span></div>
            <div className="metric-list">
              <div><span>Video asset</span><strong>{videoId ?? "—"}</strong></div>
              <div><span>Task ID</span><strong>{jobId ?? "—"}</strong></div>
              <div><span>Current state</span><strong className="state">{jobId ? "QUEUED" : "Not submitted"}</strong></div>
              <div><span>Model boundary</span><strong>Python service</strong></div>
            </div>
            <p className="panel-note">The API stores job metadata only at this stage. A worker and object storage will be added before production use.</p>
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
