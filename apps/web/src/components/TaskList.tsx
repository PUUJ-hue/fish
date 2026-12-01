import type { AnalysisJob } from "@fish/contracts";

const STATUS_CLASS: Record<AnalysisJob["status"], string> = {
  CREATED: "status-pill queued",
  QUEUED: "status-pill queued",
  RUNNING: "status-pill running",
  SUCCEEDED: "status-pill succeeded",
  FAILED: "status-pill failed",
  CANCELLED: "status-pill cancelled",
};

export function StatusPill({ status }: { status: AnalysisJob["status"] }) {
  return <span className={STATUS_CLASS[status]}>{status}</span>;
}

export function TaskList({
  jobs,
  total,
  loading,
  onSelect,
  onRefresh,
}: {
  jobs: AnalysisJob[];
  total: number;
  loading: boolean;
  onSelect: (job: AnalysisJob) => void;
  onRefresh: () => void;
}) {
  return (
    <section className="panel panel-wide" id="tasks">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">02 / Tasks</p>
          <h2>Analysis tasks</h2>
        </div>
        <div className="heading-actions">
          <span className="badge muted">{total} total</span>
          <button className="ghost-button" type="button" onClick={onRefresh} disabled={loading}>
            {loading ? "Loading…" : "Refresh"}
          </button>
        </div>
      </div>

      {jobs.length === 0 ? (
        <p className="panel-note">还没有任务。先在 Workspace 上传视频并提交分析。</p>
      ) : (
        <table className="data-table task-table">
          <thead>
            <tr>
              <th>任务</th>
              <th>状态</th>
              <th>进度</th>
              <th>模型版本</th>
              <th>创建时间</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.id}>
                <td className="mono">{job.id.slice(0, 8)}…</td>
                <td><StatusPill status={job.status} /></td>
                <td>
                  <div className="progress-track" aria-label={`progress ${job.progress}%`}>
                    <div className="progress-fill" style={{ width: `${job.progress}%` }} />
                  </div>
                  <small>{job.progress}% · {job.progressDetail?.stage ?? "—"}</small>
                </td>
                <td>{job.modelVersion}</td>
                <td>{new Date(job.createdAt).toLocaleString()}</td>
                <td>
                  <button className="ghost-button" type="button" onClick={() => onSelect(job)}>
                    详情
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
