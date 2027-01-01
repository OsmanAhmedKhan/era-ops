import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useAuth } from "../contexts/useAuth";
import { PriorityBadge, SeverityBadge, StatusBadge } from "../components/Badges";
import type { ApiResponse, AuditEvent, Comment, Incident, UserProfile } from "../types";

export function IncidentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { profile } = useAuth();

  const [incident, setIncident] = useState<Incident | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [activity, setActivity] = useState<AuditEvent[]>([]);
  const [responders, setResponders] = useState<UserProfile[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  const [selectedAssignee, setSelectedAssignee] = useState("");
  const [resolutionSummary, setResolutionSummary] = useState("");
  const [reopenReason, setReopenReason] = useState("");
  const [commentText, setCommentText] = useState("");

  useEffect(() => {
    if (!id) return;
    let active = true;

    Promise.all([
      apiRequest<ApiResponse<Incident>>(`/api/v1/incidents/${id}`),
      apiRequest<ApiResponse<Comment[]>>(`/api/v1/incidents/${id}/comments`),
      apiRequest<ApiResponse<AuditEvent[]>>(`/api/v1/incidents/${id}/activity`),
    ])
      .then(([incRes, comRes, actRes]) => {
        if (!active) return;
        setIncident(incRes.data);
        setSelectedAssignee(incRes.data.assignee?.id ?? "");
        setComments(comRes.data);
        setActivity(actRes.data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load incident.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [id, reloadKey]);

  useEffect(() => {
    if (profile?.role === "ADMIN") {
      apiRequest<ApiResponse<UserProfile[]>>("/api/v1/users?per_page=100")
        .then((res) =>
          setResponders(res.data.filter((u) => u.is_active && u.role !== "REPORTER"))
        )
        .catch(() => {});
    }
  }, [profile?.role]);

  const runAction = async (fn: () => Promise<void>) => {
    setActionError(null);
    setBusy(true);
    try {
      await fn();
      setReloadKey((k) => k + 1);
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleAssign = (e: FormEvent) => {
    e.preventDefault();
    if (!incident) return;
    void runAction(async () => {
      await apiRequest(`/api/v1/incidents/${incident.id}/assign`, {
        method: "POST",
        body: JSON.stringify({
          assignee_id: selectedAssignee || null,
          version: incident.version,
        }),
      });
    });
  };

  const handleStatus = (nextStatus: "ACKNOWLEDGED" | "IN_PROGRESS" | "CLOSED") => {
    if (!incident) return;
    void runAction(async () => {
      await apiRequest(`/api/v1/incidents/${incident.id}/status`, {
        method: "POST",
        body: JSON.stringify({ status: nextStatus, version: incident.version }),
      });
    });
  };

  const handleResolve = (e: FormEvent) => {
    e.preventDefault();
    if (!incident) return;
    void runAction(async () => {
      await apiRequest(`/api/v1/incidents/${incident.id}/resolve`, {
        method: "POST",
        body: JSON.stringify({
          resolution_summary: resolutionSummary.trim(),
          version: incident.version,
        }),
      });
      setResolutionSummary("");
    });
  };

  const handleReopen = (e: FormEvent) => {
    e.preventDefault();
    if (!incident) return;
    void runAction(async () => {
      await apiRequest(`/api/v1/incidents/${incident.id}/reopen`, {
        method: "POST",
        body: JSON.stringify({
          reason: reopenReason.trim(),
          version: incident.version,
        }),
      });
      setReopenReason("");
    });
  };

  const handleComment = (e: FormEvent) => {
    e.preventDefault();
    if (!incident || !commentText.trim()) return;
    void runAction(async () => {
      await apiRequest(`/api/v1/incidents/${incident.id}/comments`, {
        method: "POST",
        body: JSON.stringify({ content: commentText.trim() }),
      });
      setCommentText("");
    });
  };

  if (loading) {
    return <div className="text-center py-5 text-muted">Loading incident...</div>;
  }

  if (error || !incident) {
    return (
      <div>
        <div className="alert alert-danger">{error || "Incident not found."}</div>
        <Link to="/incidents" className="btn btn-outline-secondary btn-sm">
          Back to Incidents
        </Link>
      </div>
    );
  }

  const isAdmin = profile?.role === "ADMIN";
  const isAssignedResponder =
    profile?.role === "RESPONDER" && incident.assignee?.id === profile.id;
  const canWork = isAdmin || isAssignedResponder;

  return (
    <div>
      <div className="mb-3">
        <Link to="/incidents" className="small text-decoration-none">
          <i className="bi bi-arrow-left me-1" />
          Back to Incidents
        </Link>
      </div>

      {actionError && <div className="alert alert-danger py-2 small">{actionError}</div>}

      <div className="row g-4">
        <div className="col-lg-8">
          <div className="card shadow-sm mb-4">
            <div className="card-body p-4">
              <div className="d-flex flex-wrap align-items-center gap-2 mb-2">
                <span className="badge text-bg-dark">{incident.incident_number}</span>
                <StatusBadge status={incident.status} />
                <SeverityBadge severity={incident.severity} />
                <PriorityBadge priority={incident.priority} />
              </div>
              <h4 className="fw-bold mb-3">{incident.title}</h4>
              <p className="mb-0" style={{ whiteSpace: "pre-wrap" }}>
                {incident.description}
              </p>

              {incident.resolution_summary && (
                <div className="alert alert-success mt-4 mb-0">
                  <div className="fw-bold small mb-1">Resolution Summary</div>
                  <div>{incident.resolution_summary}</div>
                </div>
              )}
            </div>
          </div>

          {/* Comments */}
          <div className="card shadow-sm mb-4">
            <div className="card-header bg-white fw-bold">
              Comments &amp; Investigation Updates ({comments.length})
            </div>
            <div className="card-body">
              {comments.length === 0 ? (
                <p className="text-muted small">No comments yet.</p>
              ) : (
                <div className="mb-3">
                  {comments.map((c) => (
                    <div key={c.id} className="border rounded p-3 mb-2 bg-light">
                      <div className="d-flex justify-content-between small mb-1">
                        <strong>
                          {c.author?.display_name ?? "Unknown"}{" "}
                          <span className="badge bg-secondary ms-1">{c.author?.role}</span>
                        </strong>
                        <span className="text-muted">
                          {new Date(c.created_at).toLocaleString()}
                        </span>
                      </div>
                      <div style={{ whiteSpace: "pre-wrap" }}>{c.content}</div>
                    </div>
                  ))}
                </div>
              )}

              <form onSubmit={handleComment}>
                <textarea
                  className="form-control mb-2"
                  rows={3}
                  placeholder="Add an investigation update or comment..."
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  required
                />
                <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
                  Post Comment
                </button>
              </form>
            </div>
          </div>

          {/* Activity Timeline */}
          <div className="card shadow-sm">
            <div className="card-header bg-white fw-bold">Activity Timeline</div>
            <div className="card-body">
              <ul className="list-unstyled mb-0 small">
                {activity.map((ev) => (
                  <li key={ev.id} className="pb-2 mb-2 border-bottom">
                    <span className="fw-semibold">{ev.action.replace(/_/g, " ")}</span>
                    <span className="text-muted ms-2">
                      {new Date(ev.created_at).toLocaleString()}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Sidebar: Metadata & Workflow Actions */}
        <div className="col-lg-4">
          <div className="card shadow-sm mb-4">
            <div className="card-header bg-white fw-bold">Details</div>
            <div className="card-body small">
              <div className="mb-2">
                <span className="text-muted">Category:</span>{" "}
                <strong>{incident.category?.name ?? "—"}</strong>
              </div>
              <div className="mb-2">
                <span className="text-muted">Reporter:</span>{" "}
                <strong>{incident.reporter?.display_name ?? "—"}</strong>
              </div>
              <div className="mb-2">
                <span className="text-muted">Assignee:</span>{" "}
                <strong>{incident.assignee?.display_name ?? "Unassigned"}</strong>
              </div>
              <div className="mb-2">
                <span className="text-muted">Created:</span>{" "}
                {new Date(incident.created_at).toLocaleString()}
              </div>
              <div>
                <span className="text-muted">Updated:</span>{" "}
                {new Date(incident.updated_at).toLocaleString()}
              </div>
            </div>
          </div>

          {isAdmin && (
            <div className="card shadow-sm mb-4">
              <div className="card-header bg-white fw-bold">Assign Responder</div>
              <div className="card-body">
                <form onSubmit={handleAssign}>
                  <select
                    className="form-select form-select-sm mb-2"
                    value={selectedAssignee}
                    onChange={(e) => setSelectedAssignee(e.target.value)}
                  >
                    <option value="">Unassigned</option>
                    {responders.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.display_name} ({u.role})
                      </option>
                    ))}
                  </select>
                  <button type="submit" className="btn btn-dark btn-sm w-100" disabled={busy}>
                    Save Assignment
                  </button>
                </form>
              </div>
            </div>
          )}

          {canWork && (
            <div className="card shadow-sm">
              <div className="card-header bg-white fw-bold">Workflow Actions</div>
              <div className="card-body d-flex flex-column gap-2">
                {incident.status === "OPEN" && (
                  <>
                    <button
                      className="btn btn-warning btn-sm"
                      disabled={busy}
                      onClick={() => handleStatus("ACKNOWLEDGED")}
                    >
                      Acknowledge Incident
                    </button>
                    <button
                      className="btn btn-primary btn-sm"
                      disabled={busy}
                      onClick={() => handleStatus("IN_PROGRESS")}
                    >
                      Start Investigation (In Progress)
                    </button>
                  </>
                )}

                {incident.status === "ACKNOWLEDGED" && (
                  <button
                    className="btn btn-primary btn-sm"
                    disabled={busy}
                    onClick={() => handleStatus("IN_PROGRESS")}
                  >
                    Start Investigation (In Progress)
                  </button>
                )}

                {incident.status === "IN_PROGRESS" && (
                  <form onSubmit={handleResolve}>
                    <label className="form-label small fw-semibold">Resolution Summary</label>
                    <textarea
                      className="form-control form-control-sm mb-2"
                      rows={3}
                      value={resolutionSummary}
                      onChange={(e) => setResolutionSummary(e.target.value)}
                      required
                      minLength={10}
                      placeholder="Describe root cause and fix..."
                    />
                    <button type="submit" className="btn btn-success btn-sm w-100" disabled={busy}>
                      Mark Resolved
                    </button>
                  </form>
                )}

                {incident.status === "RESOLVED" && isAdmin && (
                  <button
                    className="btn btn-secondary btn-sm"
                    disabled={busy}
                    onClick={() => handleStatus("CLOSED")}
                  >
                    Close Incident
                  </button>
                )}

                {(incident.status === "RESOLVED" ||
                  (incident.status === "CLOSED" && isAdmin)) && (
                  <form onSubmit={handleReopen} className="mt-2 pt-2 border-top">
                    <label className="form-label small fw-semibold">Reopen Reason</label>
                    <input
                      type="text"
                      className="form-control form-control-sm mb-2"
                      value={reopenReason}
                      onChange={(e) => setReopenReason(e.target.value)}
                      required
                      minLength={5}
                      placeholder="Why is this being reopened?"
                    />
                    <button
                      type="submit"
                      className="btn btn-outline-danger btn-sm w-100"
                      disabled={busy}
                    >
                      Reopen Incident
                    </button>
                  </form>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}