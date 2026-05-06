import { AlertTriangle, Building2, FileText, LayoutDashboard, Settings, Users } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/stores/auth";

const items = [
  { to: "/admin", label: "Stats", icon: LayoutDashboard, end: true },
  { to: "/admin/users", label: "Users", icon: Users },
  { to: "/admin/orgs", label: "Organizations", icon: Building2 },
  { to: "/admin/errors", label: "Errors", icon: AlertTriangle },
  { to: "/admin/audit", label: "Audit", icon: FileText },
  { to: "/admin/settings", label: "Settings", icon: Settings },
];

export function AdminLayout() {
  const { t } = useTranslation();
  const logout = useAuthStore((s) => s.logout);

  return (
    <div className="flex min-h-screen">
      <aside className="w-60 border-r bg-muted/20 p-4 space-y-2">
        <Link to="/admin" className="block font-bold text-lg mb-4">⚙ Super Admin</Link>
        {items.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex items-center gap-2 rounded-md px-3 py-2 text-sm ${
                isActive ? "bg-primary/10 text-primary font-medium" : "hover:bg-muted"
              }`
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
        <div className="pt-4 mt-4 border-t">
          <Button variant="ghost" size="sm" onClick={logout} className="w-full justify-start">
            {t("nav.logout")}
          </Button>
        </div>
      </aside>
      <main className="flex-1 p-6 overflow-auto"><Outlet /></main>
    </div>
  );
}
