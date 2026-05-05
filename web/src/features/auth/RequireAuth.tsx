import { useQuery } from "@tanstack/react-query";
import { Navigate, Outlet } from "react-router-dom";

import api from "@/lib/api";
import { useAuthStore, type User } from "@/stores/auth";

export function RequireAuth({ requireSuperAdmin = false }: { requireSuperAdmin?: boolean } = {}) {
  const token = useAuthStore((s) => s.accessToken);
  const setUser = useAuthStore((s) => s.setUser);
  const user = useAuthStore((s) => s.user);

  const { isError, isLoading, data } = useQuery({
    queryKey: ["me"],
    enabled: !!token,
    queryFn: async () => {
      const r = await api.get<User>("/auth/me");
      setUser(r.data);
      return r.data;
    },
  });

  if (!token) return <Navigate to="/login" replace />;
  if (isLoading) return <div className="p-8 text-sm text-muted-foreground">Loading…</div>;
  if (isError) return <Navigate to="/login" replace />;

  const u = data ?? user;
  if (requireSuperAdmin && u?.role !== "super_admin") {
    return <Navigate to="/app" replace />;
  }

  return <Outlet />;
}
