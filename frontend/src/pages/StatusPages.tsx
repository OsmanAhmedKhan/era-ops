import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="container py-5 text-center">
      <h1 className="display-4 fw-bold text-muted">404</h1>
      <p className="lead mb-4">The page you are looking for does not exist.</p>
      <Link to="/" className="btn btn-primary">Return Home</Link>
    </div>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="container py-5 text-center">
      <h1 className="display-4 fw-bold text-danger">403</h1>
      <p className="lead mb-4">You do not have permission to access this page.</p>
      <Link to="/dashboard" className="btn btn-primary">Back to Dashboard</Link>
    </div>
  );
}