import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useAuth } from "../contexts/useAuth";
import { SeverityBadge, StatusBadge } from "../components/Badges";
import type {
  ApiResponse,
  AuditEvent,
  DashboardStatistics,
  DashboardSummary,
  Incident,
} from "../types";

interface RecentActivityData {
  recent_incidents: Incident[];
  recent_events: AuditEvent[];
}

export function DashboardPage() {
  const { profile } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [stats, setStats] = useState<DashboardStatistics | null>(null);
  const [activity, setActivity] = useState<RecentActivityData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<ApiResponse<DashboardSummary>>("/api/v1/dashboard/summary"),
      apiRequest<ApiResponse<DashboardStatistics>>("/api/v1/dashboard/statistics"),
      apiRequest<ApiResponse<RecentActivityData>>("/api/v1/dashboard/recent-activity"),
    ])
      .then(([sumRes, statRes, actRes]) => {
        if (!active) return;
        setSummary(sumRes.data);
        setStats(statRes.data);
        setActivity(actRes.data);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load dashboard.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="d-flex align-items-center gap-2 py-5 justify-content-center">
        <div className="spinner-border spinner-border-sm text-primary" role="status" />
        <span className="text-muted">Loading dashboard metrics...</span>
      </div>
    );
  }

  if (error || !summary) {
    return <div className="alert alert-danger">{error || "Unable to load dashboard."}</div>;
  }

  const statCards = [
    { label: "Total Incidents", value: summary.total_incidents, cls: "text-dark" },
    { label: "Open", value: summary.open_incidents, cls: "text-danger" },
    { label: "In Progress", value: summary.in_progress_incidents, cls: "text-primary" },
    { label: "Resolved", value: summary.resolved_incidents, cls: "text-success" },
    { label: "Closed", value: summary.closed_incidents, cls: "text-secondary" },
    {
      label: "Critical / High",
      value: summary.critical_incidents + summary.high_incidents,
      cls: "text-warning-emphasis",
    },
  ];

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
        <div>
          <h3 className="fw-bold mb-0">{profile?.role} Dashboard</h3>
          <p className="text-muted small mb-0">
            Live operational overview for {profile?.display_name}
          </p>
        </div>
        <Link to="/incidents/new" className="btn btn-primary">
          <i className="bi bi-plus-lg me-1" />
          Report Incident
        </Link>
      </div>

      {profile?.role === "RESPONDER" && (
        <div className="row g-3 mb-4">
          <div className="col-md-4">
            <div className="card border-primary shadow-sm">
              <div className="card-body">
                <div className="text-muted small">Assigned to Me</div>
                <div className="fs-3 fw-bold text-primary">{summary.assigned_to_me ?? 0}</div>
              </div>
            </div>
          </div>
          <div className="col-md-4">
            <div className="card border-warning shadow-sm">
              <div className="card-body">
                <div className="text-muted small">Requiring Attention</div>
                <div className="fs-3 fw-bold text-warning-emphasis">
                  {summary.assigned_requiring_attention ?? 0}
                </div>
              </div>
            </div>
          </div>
          <div className="col-md-4">
            <div className="card border-info shadow-sm">
              <div className="card-body">
                <div className="text-muted small">My In-Progress</div>
                <div className="fs-3 fw-bold text-info-emphasis">
                  {summary.assigned_in_progress ?? 0}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="row g-3 mb-4">
        {statCards.map((card) => (
          <div className="col-6 col-md-4 col-xl-2" key={card.label}>
            <div className="card shadow-sm h-100">
              <div className="card-body">
                <div className="text-muted small">{card.label}</div>
                <div className={`fs-3 fw-bold ${card.cls}`}>{card.value}</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="row g-4">
        <div className="col-lg-8">
          <div className="card shadow-sm">
            <div className="card-header bg-white d-flex justify-content-between align-items-center">
              <h6 className="mb-0 fw-bold">Recently Updated Incidents</h6>
              <Link to="/incidents" className="small text-decoration-none">
                View all
              </Link>
            </div>
            <div className="table-responsive">
              <table className="table table-hover align-middle mb-0">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Title</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {activity?.recent_incidents.length ? (
                    activity.recent_incidents.map((inc) => (
                      <tr key={inc.id}>
                        <td className="fw-semibold text-nowrap">
                          <Link to={`/incidents/${inc.id}`} className="text-decoration-none">
                            {inc.incident_number}
                          </Link>
                        </td>
                        <td>{inc.title}</td>
                        <td>
                          <SeverityBadge severity={inc.severity} />
                        </td>
                        <td>
                          <StatusBadge status={inc.status} />
                        </td>
                        <td className="small text-muted text-nowrap">
                          {new Date(inc.updated_at).toLocaleString()}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={5} className="text-center text-muted py-4">
                        No incidents recorded yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="col-lg-4">
          <div className="card shadow-sm mb-4">
            <div className="card-header bg-white">
              <h6 className="mb-0 fw-bold">By Severity</h6>
            </div>
            <div className="card-body">
              {stats && Object.keys(stats.by_severity).length > 0 ? (
                <ul className="list-group list-group-flush">
                  {Object.entries(stats.by_severity).map(([sev, count]) => (
                    <li
                      key={sev}
                      className="list-group-item d-flex justify-content-between align-items-center px-0"
                    >
                      <span>{sev}</span>
                      <span className="badge bg-dark rounded-pill">{count}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-muted small mb-0">No data yet.</p>
              )}
            </div>
          </div>

          <div className="card shadow-sm">
            <div className="card-header bg-white">
              <h6 className="mb-0 fw-bold">Recent Activity</h6>
            </div>
            <div className="card-body">
              {activity?.recent_events.length ? (
                <ul className="list-unstyled mb-0 small">
                  {activity.recent_events.slice(0, 8).map((ev) => (
                    <li key={ev.id} className="pb-2 mb-2 border-bottom">
                      <div className="fw-semibold">{ev.action.replace(/_/g, " ")}</div>
                      <div className="text-muted">
                        {new Date(ev.created_at).toLocaleString()}
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-muted small mb-0">No recent activity.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}