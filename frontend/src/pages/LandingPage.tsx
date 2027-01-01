import { Link } from "react-router-dom";

export function LandingPage() {
  return (
    <div>
      <section className="bg-dark text-light py-5">
        <div className="container py-4">
          <div className="row align-items-center g-4">
            <div className="col-lg-7">
              <span className="badge bg-primary mb-3">Open-Source Incident Management</span>
              <h1 className="display-5 fw-bold mb-3">
                Track, triage, and resolve operational incidents with full traceability.
              </h1>
              <p className="lead text-secondary mb-4">
                ERA Ops gives engineering, DevOps, and IT teams a centralized workflow with
                backend-enforced RBAC, structured lifecycle transitions, audit logs, and
                real-time operational dashboards.
              </p>
              <div className="d-flex flex-wrap gap-2">
                <Link to="/register" className="btn btn-primary btn-lg">
                  Create Free Account
                </Link>
                <Link to="/login" className="btn btn-outline-light btn-lg">
                  Sign In
                </Link>
              </div>
            </div>
            <div className="col-lg-5">
              <div className="card bg-body-tertiary text-dark border-0 shadow">
                <div className="card-body p-4">
                  <h6 className="text-uppercase text-muted fw-bold small mb-3">
                    Structured Incident Lifecycle
                  </h6>
                  <ol className="list-group list-group-numbered list-group-flush">
                    <li className="list-group-item bg-transparent">
                      <strong>OPEN</strong> — Reported &amp; awaiting triage
                    </li>
                    <li className="list-group-item bg-transparent">
                      <strong>ACKNOWLEDGED</strong> — Responder assigned &amp; reviewing
                    </li>
                    <li className="list-group-item bg-transparent">
                      <strong>IN PROGRESS</strong> — Active investigation &amp; updates
                    </li>
                    <li className="list-group-item bg-transparent">
                      <strong>RESOLVED</strong> — Fixed with mandatory summary
                    </li>
                    <li className="list-group-item bg-transparent">
                      <strong>CLOSED</strong> — Verified &amp; archived with audit trail
                    </li>
                  </ol>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="py-5">
        <div className="container">
          <div className="row g-4">
            <div className="col-md-4">
              <div className="card h-100 shadow-sm">
                <div className="card-body">
                  <i className="bi bi-lock-fill text-primary fs-3 mb-2 d-block" />
                  <h5 className="card-title">Server-Enforced RBAC</h5>
                  <p className="card-text text-muted small">
                    Distinct Administrator, Responder, and Reporter permissions verified on
                    every API request with Supabase JWTs.
                  </p>
                </div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card h-100 shadow-sm">
                <div className="card-body">
                  <i className="bi bi-clock-history text-primary fs-3 mb-2 d-block" />
                  <h5 className="card-title">Immutable Audit History</h5>
                  <p className="card-text text-muted small">
                    Every assignment, status transition, resolution, and role change is
                    recorded server-side for complete accountability.
                  </p>
                </div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card h-100 shadow-sm">
                <div className="card-body">
                  <i className="bi bi-bar-chart-line-fill text-primary fs-3 mb-2 d-block" />
                  <h5 className="card-title">Live Operational Dashboards</h5>
                  <p className="card-text text-muted small">
                    Role-scoped metrics derived directly from PostgreSQL—tracking severity,
                    status distribution, and responder workload.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}