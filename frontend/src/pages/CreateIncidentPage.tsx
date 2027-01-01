import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../api/client";
import type { ApiResponse, Category, Incident, PriorityLevel, SeverityLevel } from "../types";

export function CreateIncidentPage() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState<Category[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [severity, setSeverity] = useState<SeverityLevel>("MEDIUM");
  const [priority, setPriority] = useState<PriorityLevel>("MEDIUM");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    apiRequest<ApiResponse<Category[]>>("/api/v1/categories")
      .then((res) => {
        setCategories(res.data);
        if (res.data.length > 0) setCategoryId(res.data[0].id);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load categories.");
      });
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await apiRequest<ApiResponse<Incident>>("/api/v1/incidents", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          description: description.trim(),
          category_id: categoryId,
          severity,
          priority,
        }),
      });
      navigate(`/incidents/${res.data.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create incident.");
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto" style={{ maxWidth: 720 }}>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h3 className="fw-bold mb-0">Report New Incident</h3>
        <Link to="/incidents" className="btn btn-outline-secondary btn-sm">
          Cancel
        </Link>
      </div>

      <div className="card shadow-sm">
        <div className="card-body p-4">
          {error && <div className="alert alert-danger py-2 small">{error}</div>}

          <form onSubmit={(e) => void handleSubmit(e)}>
            <div className="mb-3">
              <label htmlFor="incTitle" className="form-label">Title</label>
              <input
                id="incTitle"
                type="text"
                className="form-control"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                minLength={5}
                maxLength={200}
                placeholder="Brief summary of the incident"
              />
            </div>

            <div className="mb-3">
              <label htmlFor="incDesc" className="form-label">Description</label>
              <textarea
                id="incDesc"
                className="form-control"
                rows={5}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
                minLength={10}
                placeholder="Steps to reproduce, affected services, error messages, and impact..."
              />
            </div>

            <div className="row g-3 mb-4">
              <div className="col-md-4">
                <label htmlFor="incCategory" className="form-label">Category</label>
                <select
                  id="incCategory"
                  className="form-select"
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                  required
                >
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-md-4">
                <label htmlFor="incSeverity" className="form-label">Severity (Impact)</label>
                <select
                  id="incSeverity"
                  className="form-select"
                  value={severity}
                  onChange={(e) => setSeverity(e.target.value as SeverityLevel)}
                >
                  <option value="CRITICAL">Critical</option>
                  <option value="HIGH">High</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="LOW">Low</option>
                </select>
              </div>
              <div className="col-md-4">
                <label htmlFor="incPriority" className="form-label">Priority (Urgency)</label>
                <select
                  id="incPriority"
                  className="form-select"
                  value={priority}
                  onChange={(e) => setPriority(e.target.value as PriorityLevel)}
                >
                  <option value="CRITICAL">Critical</option>
                  <option value="HIGH">High</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="LOW">Low</option>
                </select>
              </div>
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting || !categoryId}>
              {submitting ? "Submitting..." : "Submit Incident"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}