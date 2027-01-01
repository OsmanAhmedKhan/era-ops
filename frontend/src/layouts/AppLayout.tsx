import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/useAuth";
import { apiRequest } from "../api/client";
import type { ApiResponse, NotificationItem } from "../types";

export function AppLayout() {
  const { profile, signOut } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    apiRequest<ApiResponse<NotificationItem[]>>("/api/v1/notifications?per_page=1")
      .then((res) => {
        if (active) setUnreadCount(res.meta?.unread_count ?? 0);
      })
      .catch(() => {
        // Non-blocking badge fetch
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSignOut = async () => {
    await signOut();
    navigate("/login");
  };

  return (
    <div className="d-flex flex-column min-vh-100">
      <nav className="navbar navbar-expand-lg navbar-dark bg-dark shadow-sm">
        <div className="container-fluid px-4">
          <Link className="navbar-brand fw-bold d-flex align-items-center gap-2" to="/dashboard">
            <i className="bi bi-shield-check text-primary" />
            ERA Ops
          </Link>

          <button
            className="navbar-toggler"
            type="button"
            data-bs-toggle="collapse"
            data-bs-target="#eraOpsNav"
            aria-controls="eraOpsNav"
            aria-expanded="false"
            aria-label="Toggle navigation"
          >
            <span className="navbar-toggler-icon" />
          </button>

          <div className="collapse navbar-collapse" id="eraOpsNav">
            <ul className="navbar-nav me-auto mb-2 mb-lg-0">
              <li className="nav-item">
                <NavLink className="nav-link" to="/dashboard">
                  <i className="bi bi-speedometer2 me-1" />
                  Dashboard
                </NavLink>
              </li>
              <li className="nav-item">
                <NavLink className="nav-link" to="/incidents">
                  <i className="bi bi-exclamation-octagon me-1" />
                  Incidents
                </NavLink>
              </li>
              {profile?.role === "ADMIN" && (
                <>
                  <li className="nav-item">
                    <NavLink className="nav-link" to="/users">
                      <i className="bi bi-people me-1" />
                      Users
                    </NavLink>
                  </li>
                  <li className="nav-item">
                    <NavLink className="nav-link" to="/audit">
                      <i className="bi bi-journal-text me-1" />
                      Audit Logs
                    </NavLink>
                  </li>
                </>
              )}
            </ul>

            <div className="d-flex align-items-center gap-3">
              <NavLink
                to="/notifications"
                className="btn btn-outline-light btn-sm position-relative"
                aria-label="Notifications"
              >
                <i className="bi bi-bell" />
                {unreadCount > 0 && (
                  <span className="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">
                    {unreadCount}
                  </span>
                )}
              </NavLink>

              <NavLink to="/profile" className="text-light text-decoration-none small">
                <span className="fw-semibold">{profile?.display_name}</span>
                <span className="badge bg-secondary ms-2">{profile?.role}</span>
              </NavLink>

              <button className="btn btn-outline-light btn-sm" onClick={() => void handleSignOut()}>
                Sign Out
              </button>
            </div>
          </div>
        </div>
      </nav>

      <main className="container-fluid px-4 py-4 flex-grow-1">
        <Outlet />
      </main>
    </div>
  );
}