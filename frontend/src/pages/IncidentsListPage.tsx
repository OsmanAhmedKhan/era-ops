import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { PriorityBadge, SeverityBadge, StatusBadge } from "../components/Badges";
import type { ApiResponse, Category, Incident, PaginationMeta } from "../types";

export function IncidentsListPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [status, setStatus] = useState("");
  const [severity, setSeverity] = useState("");
  const [priority, setPriority] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    apiRequest<ApiResponse<Category[]>>("/api/v1/categories")
      .then((res) => setCategories(res.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;

    const params = new URLSearchParams({ page: String(page), per_page: "15" });
    if (q) params.set("q", q);
    if (status) params.set("status", status);
    if (severity) params.set("severity", severity);
    if (priority) params.set("priority", priority);
    if (categoryId) params.set("category_id", categoryId);

    apiRequest<ApiResponse<Incident[]>>(`/api/v1/incidents?${params.toString()}`)
      .then((res) => {
        if (!active) return;
        setIncidents(res.data);
        setMeta(res.meta ?? null);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load incidents.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [q, status, severity, priority, categoryId, page]);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    setPage(1);
    setQ(searchInput.trim());
  };

  const resetFilters = () => {
    setSearchInput("");
    setQ("");
    setStatus("");
    setSeverity("");
    setPriority("");
    setCategoryId("");
    setPage(1);
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
        <div>
          <h3 className="fw-bold mb-0">Incidents</h3>
          <p className="text-muted small mb-0">
            Search, filter, and track operational incidents
          </p>
        </div>
        <Link to="/incidents/new" className="btn btn-primary">
          <i className="bi bi-plus-lg me-1" />
          Report Incident
        </Link>
      </div>

      <div className="card shadow-sm mb-4">
        <div className="card-body">
          <form className="row g-2 align-items-end" onSubmit={handleSearch}>
            <div className="col-md-3">
              <label className="form-label small mb-1">Search (ID or Title)</label>
              <input
                type="text"
                className="form-control form-control-sm"
                placeholder="e.g. INC-0001 or API"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
              />
            </div>
            <div className="col-6 col-md-2">
              <label className="form-label small mb-1">Status</label>
              <select
                className="form-select form-select-sm"
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All</option>
                <option value="OPEN">Open</option>
                <option value="ACKNOWLEDGED">Acknowledged</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="RESOLVED">Resolved</option>
                <option value="CLOSED">Closed</option>
              </select>
            </div>
            <div className="col-6 col-md-2">
              <label className="form-label small mb-1">Severity</label>
              <select
                className="form-select form-select-sm"
                value={severity}
                onChange={(e) => {
                  setSeverity(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
            </div>
            <div className="col-6 col-md-2">
              <label className="form-label small mb-1">Priority</label>
              <select
                className="form-select form-select-sm"
                value={priority}
                onChange={(e) => {
                  setPriority(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
            </div>
            <div className="col-6 col-md-2">
              <label className="form-label small mb-1">Category</label>
              <select
                className="form-select form-select-sm"
                value={categoryId}
                onChange={(e) => {
                  setCategoryId(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-1 d-flex gap-1">
              <button type="submit" className="btn btn-dark btn-sm w-100">
                Go
              </button>
              <button
                type="button"
                className="btn btn-outline-secondary btn-sm"
                onClick={resetFilters}
                title="Reset filters"
              >
                <i className="bi bi-x-lg" />
              </button>
            </div>
          </form>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card shadow-sm">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Category</th>
                <th>Severity</th>
                <th>Priority</th>
                <th>Status</th>
                <th>Assignee</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={8} className="text-center py-4 text-muted">
                    Loading incidents...
                  </td>
                </tr>
              ) : incidents.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-4 text-muted">
                    No incidents match the current filters.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr key={inc.id}>
                    <td className="fw-semibold text-nowrap">
                      <Link to={`/incidents/${inc.id}`} className="text-decoration-none">
                        {inc.incident_number}
                      </Link>
                    </td>
                    <td>{inc.title}</td>
                    <td className="small">{inc.category?.name ?? "—"}</td>
                    <td>
                      <SeverityBadge severity={inc.severity} />
                    </td>
                    <td>
                      <PriorityBadge priority={inc.priority} />
                    </td>
                    <td>
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="small">
                      {inc.assignee ? (
                        inc.assignee.display_name
                      ) : (
                        <span className="text-muted">Unassigned</span>
                      )}
                    </td>
                    <td className="small text-muted text-nowrap">
                      {new Date(inc.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {meta && meta.pages > 1 && (
          <div className="card-footer bg-white d-flex justify-content-between align-items-center">
            <span className="small text-muted">
              Page {meta.page} of {meta.pages} ({meta.total} total)
            </span>
            <div className="btn-group btn-group-sm">
              <button
                className="btn btn-outline-secondary"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Previous
              </button>
              <button
                className="btn btn-outline-secondary"
                disabled={page >= meta.pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}