import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import type { ApiResponse, UserProfile, UserRole } from "../types";

export function UsersPage() {
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    apiRequest<ApiResponse<UserProfile[]>>("/api/v1/users?per_page=100")
      .then((res) => {
        if (!active) return;
        setUsers(res.data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load users.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  const handleRoleChange = async (userId: string, role: UserRole) => {
    setActionError(null);
    setBusyId(userId);
    try {
      await apiRequest(`/api/v1/users/${userId}/role`, {
        method: "PATCH",
        body: JSON.stringify({ role }),
      });
      setReloadKey((k) => k + 1);
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Failed to update role.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <h3 className="fw-bold mb-1">User Management</h3>
      <p className="text-muted small mb-4">
        Manage application roles. All role changes are recorded in the audit log.
      </p>

      {error && <div className="alert alert-danger">{error}</div>}
      {actionError && <div className="alert alert-warning py-2 small">{actionError}</div>}

      <div className="card shadow-sm">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead>
              <tr>
                <th>Display Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th>Joined</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={5} className="text-center py-4 text-muted">
                    Loading users...
                  </td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id}>
                    <td className="fw-semibold">{u.display_name}</td>
                    <td>{u.email}</td>
                    <td style={{ width: 180 }}>
                      <select
                        className="form-select form-select-sm"
                        value={u.role}
                        disabled={busyId === u.id}
                        onChange={(e) => void handleRoleChange(u.id, e.target.value as UserRole)}
                      >
                        <option value="REPORTER">REPORTER</option>
                        <option value="RESPONDER">RESPONDER</option>
                        <option value="ADMIN">ADMIN</option>
                      </select>
                    </td>
                    <td>
                      <span className={`badge ${u.is_active ? "bg-success" : "bg-secondary"}`}>
                        {u.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="small text-muted">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}