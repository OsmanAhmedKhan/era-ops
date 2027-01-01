import { useState, type FormEvent } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../contexts/useAuth";

export function ProfilePage() {
  const { profile, refreshProfile } = useAuth();
  const [displayName, setDisplayName] = useState(profile?.display_name ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    setSaving(true);
    try {
      await apiRequest("/api/v1/users/me", {
        method: "PATCH",
        body: JSON.stringify({ display_name: displayName.trim() }),
      });
      await refreshProfile();
      setMessage("Profile updated successfully.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto" style={{ maxWidth: 540 }}>
      <h3 className="fw-bold mb-4">Account Profile</h3>
      <div className="card shadow-sm">
        <div className="card-body p-4">
          {message && <div className="alert alert-success py-2 small">{message}</div>}
          {error && <div className="alert alert-danger py-2 small">{error}</div>}

          <div className="mb-3">
            <label className="form-label small text-muted mb-1">Email</label>
            <input type="text" className="form-control" value={profile?.email ?? ""} disabled />
          </div>
          <div className="mb-3">
            <label className="form-label small text-muted mb-1">Role</label>
            <input type="text" className="form-control" value={profile?.role ?? ""} disabled />
          </div>

          <form onSubmit={(e) => void handleSubmit(e)}>
            <div className="mb-3">
              <label htmlFor="profileName" className="form-label">Display Name</label>
              <input
                id="profileName"
                type="text"
                className="form-control"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                required
                minLength={2}
                maxLength={120}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}