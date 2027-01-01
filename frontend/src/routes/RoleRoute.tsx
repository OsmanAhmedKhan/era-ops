import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../contexts/useAuth";
import type { UserRole } from "../types";

export function RoleRoute({ allowedRoles }: { allowedRoles: UserRole[] }) {
  const { profile } = useAuth();

  if (!profile || !allowedRoles.includes(profile.role)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return <Outlet />;
}