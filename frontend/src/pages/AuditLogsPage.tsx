import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import type { ApiResponse, AuditEvent, PaginationMeta } from "../types";

export function AuditLogsPage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiRequest<ApiResponse<AuditEvent[]>>(`/api/v1/audit-logs?page=${page}&per_page=25`)
      .then((res) => {
        if (!active) return;
        setEvents(res.data);
        setMeta(res.meta ?? null);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load audit logs.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [page]);

  return (
    <div>
      <h3 className="fw-bold mb-1">Audit Logs</h3>
      <p className="text-muted small mb-4">
        Immutable server-side record of operational and administrative actions.
      </p>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card shadow-sm">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0 small">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Action</th>
                <th>Entity</th>
                <th>Actor ID</th>
                <th>Changes</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={5} className="text-center py-4 text-muted">
                    Loading audit logs...
                  </td>
                </tr>
              ) : events.length === 0 ? (
                <tr>
                  <td colSpan={5} className="text-center py-4 text-muted">
                    No audit events recorded yet.
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.id}>
                    <td className="text-nowrap">{new Date(ev.created_at).toLocaleString()}</td>
                    <td className="fw-semibold">{ev.action}</td>
                    <td>
                      {ev.entity_type} <span className="text-muted">({ev.entity_id.slice(0, 8)})</span>
                    </td>
                    <td className="text-muted">{ev.actor_id.slice(0, 8)}</td>
                    <td>
                      <code>{JSON.stringify(ev.new_state ?? ev.metadata ?? {})}</code>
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
              Page {meta.page} of {meta.pages} ({meta.total} events)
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