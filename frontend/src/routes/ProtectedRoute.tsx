import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../contexts/useAuth";

export function ProtectedRoute() {
  const { session, profile, loading, authError, refreshProfile, signOut } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="d-flex flex-column justify-content-center align-items-center vh-100 gap-3">
        <div className="spinner-border text-primary" role="status" aria-label="Loading" />
        <p className="text-muted mb-0">Connecting to ERA Ops...</p>
      </div>
    );
  }

  if (!session) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (authError || !profile) {
    return (
      <div className="container py-5">
        <div className="card shadow-sm mx-auto" style={{ maxWidth: 520 }}>
          <div className="card-body p-4">
            <h5 className="card-title text-danger mb-2">
              <i className="bi bi-exclamation-triangle me-2" />
              Unable to Load Account Profile
            </h5>
            <p className="text-muted mb-3">
              {authError || "Your session is active, but the backend profile could not be loaded."}
            </p>
            <div className="d-flex gap-2">
              <button className="btn btn-primary" onClick={() => void refreshProfile()}>
                Retry
              </button>
              <button className="btn btn-outline-secondary" onClick={() => void signOut()}>
                Sign Out
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return <Outlet />;
}