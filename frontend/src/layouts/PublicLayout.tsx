import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../contexts/useAuth";

export function PublicLayout() {
  const { session } = useAuth();

  return (
    <div className="d-flex flex-column min-vh-100">
      <nav className="navbar navbar-expand-lg navbar-dark bg-dark border-bottom border-secondary">
        <div className="container">
          <Link className="navbar-brand fw-bold d-flex align-items-center gap-2" to="/">
            <i className="bi bi-shield-check text-primary" />
            ERA Ops
          </Link>
          <div className="ms-auto d-flex gap-2">
            {session ? (
              <Link className="btn btn-primary btn-sm" to="/dashboard">
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link className="btn btn-outline-light btn-sm" to="/login">
                  Sign In
                </Link>
                <Link className="btn btn-primary btn-sm" to="/register">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </nav>

      <main className="flex-grow-1">
        <Outlet />
      </main>

      <footer className="bg-white border-top py-3 mt-auto">
        <div className="container d-flex flex-wrap justify-content-between align-items-center small text-muted">
          <span>ERA Ops — Open-Source Incident Management System</span>
          <span>React + TypeScript + Flask + Supabase</span>
        </div>
      </footer>
    </div>
  );
}