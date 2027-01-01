import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import type { ApiResponse, NotificationItem, PaginationMeta } from "../types";

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    apiRequest<ApiResponse<NotificationItem[]>>("/api/v1/notifications?per_page=50")
      .then((res) => {
        if (!active) return;
        setItems(res.data);
        setMeta(res.meta ?? null);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load notifications.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  const markRead = async (id: string) => {
    setBusy(true);
    try {
      await apiRequest(`/api/v1/notifications/${id}/read`, { method: "PATCH" });
      setReloadKey((k) => k + 1);
    } finally {
      setBusy(false);
    }
  };

  const markAllRead = async () => {
    setBusy(true);
    try {
      await apiRequest("/api/v1/notifications/read-all", { method: "POST" });
      setReloadKey((k) => k + 1);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto" style={{ maxWidth: 820 }}>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3 className="fw-bold mb-0">Notifications</h3>
          <p className="text-muted small mb-0">
            Unread: {meta?.unread_count ?? 0}
          </p>
        </div>
        {(meta?.unread_count ?? 0) > 0 && (
          <button
            className="btn btn-outline-primary btn-sm"
            disabled={busy}
            onClick={() => void markAllRead()}
          >
            Mark All as Read
          </button>
        )}
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card shadow-sm">
        <div className="list-group list-group-flush">
          {loading ? (
            <div className="list-group-item text-center py-4 text-muted">
              Loading notifications...
            </div>
          ) : items.length === 0 ? (
            <div className="list-group-item text-center py-4 text-muted">
              You have no notifications yet.
            </div>
          ) : (
            items.map((n) => (
              <div
                key={n.id}
                className={`list-group-item d-flex justify-content-between align-items-start gap-3 ${
                  n.is_read ? "" : "bg-primary-subtle"
                }`}
              >
                <div>
                  <div className="small fw-semibold text-uppercase text-muted">
                    {n.notification_type.replace(/_/g, " ")}
                  </div>
                  <div className="mb-1">{n.message}</div>
                  <div className="small text-muted">
                    {new Date(n.created_at).toLocaleString()}
                    {n.incident_id && (
                      <>
                        {" · "}
                        <Link to={`/incidents/${n.incident_id}`} className="text-decoration-none">
                          View Incident
                        </Link>
                      </>
                    )}
                  </div>
                </div>
                {!n.is_read && (
                  <button
                    className="btn btn-sm btn-outline-secondary text-nowrap"
                    disabled={busy}
                    onClick={() => void markRead(n.id)}
                  >
                    Mark Read
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}