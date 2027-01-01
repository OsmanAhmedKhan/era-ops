import type { IncidentStatus, PriorityLevel, SeverityLevel } from "../types";

const SEVERITY_MAP: Record<SeverityLevel, { cls: string; icon: string }> = {
  CRITICAL: { cls: "bg-danger", icon: "bi-exclamation-octagon-fill" },
  HIGH: { cls: "bg-warning text-dark", icon: "bi-exclamation-triangle-fill" },
  MEDIUM: { cls: "bg-info text-dark", icon: "bi-dash-circle-fill" },
  LOW: { cls: "bg-secondary", icon: "bi-info-circle-fill" },
};

const STATUS_MAP: Record<IncidentStatus, string> = {
  OPEN: "bg-danger-subtle text-danger border border-danger-subtle",
  ACKNOWLEDGED: "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
  IN_PROGRESS: "bg-primary-subtle text-primary border border-primary-subtle",
  RESOLVED: "bg-success-subtle text-success border border-success-subtle",
  CLOSED: "bg-secondary-subtle text-secondary border border-secondary-subtle",
};

export function SeverityBadge({ severity }: { severity: SeverityLevel }) {
  const cfg = SEVERITY_MAP[severity];
  return (
    <span className={`badge ${cfg.cls}`}>
      <i className={`bi ${cfg.icon} me-1`} aria-hidden="true" />
      {severity}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  return <span className="badge text-bg-light border">{priority}</span>;
}

export function StatusBadge({ status }: { status: IncidentStatus }) {
  return <span className={`badge ${STATUS_MAP[status]}`}>{status.replace("_", " ")}</span>;
}