import { LayoutDashboard, Menu, PhoneCall, X } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink } from "react-router-dom";

import { LanguageSwitcher } from "@/components/common/LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/stores/auth";

export function Header() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const user = useAuthStore((s) => s.user);
  const token = useAuthStore((s) => s.accessToken);
  const logout = useAuthStore((s) => s.logout);
  const isAuthed = !!token && !!user;
  const dashboardPath = user?.role === "super_admin" ? "/admin" : "/app";

  const links = [
    { to: "/features", label: t("nav.features") },
    { to: "/pricing", label: t("nav.pricing") },
    { to: "/about", label: t("nav.about") },
    { to: "/blog", label: t("nav.blog") },
    { to: "/testimonials", label: t("nav.testimonials") },
    { to: "/contact", label: t("nav.contact") },
  ];

  return (
    <header className="sticky top-0 z-50 border-b bg-background/80 backdrop-blur">
      <div className="container mx-auto flex h-16 items-center justify-between px-4">
        <Link to="/" className="flex items-center gap-2 font-bold text-lg">
          <PhoneCall className="h-6 w-6 text-primary" />
          {t("brand")}
        </Link>
        <nav className="hidden lg:flex items-center gap-6 text-sm">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                `transition-colors ${isActive ? "text-primary font-medium" : "hover:text-primary"}`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden md:flex items-center gap-3">
          <LanguageSwitcher />
          {isAuthed ? (
            <>
              <Link to={dashboardPath}>
                <Button size="sm" variant="default">
                  <LayoutDashboard className="h-4 w-4 mr-2" />
                  {t("nav.dashboard")}
                </Button>
              </Link>
              <Button size="sm" variant="ghost" onClick={logout}>{t("nav.logout")}</Button>
            </>
          ) : (
            <>
              <Link to="/login"><Button variant="ghost" size="sm">{t("nav.login")}</Button></Link>
              <Link to="/signup"><Button size="sm">{t("nav.signup")}</Button></Link>
            </>
          )}
        </div>
        <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(!open)}>
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </Button>
      </div>
      {open && (
        <div className="lg:hidden border-t bg-background px-4 py-4 space-y-2">
          {links.map((l) => (
            <Link key={l.to} to={l.to} onClick={() => setOpen(false)} className="block py-2 text-sm">
              {l.label}
            </Link>
          ))}
          <div className="flex gap-2 pt-2">
            {isAuthed ? (
              <>
                <Link to={dashboardPath} className="flex-1"><Button size="sm" className="w-full">{t("nav.dashboard")}</Button></Link>
                <Button size="sm" variant="outline" className="flex-1" onClick={logout}>{t("nav.logout")}</Button>
              </>
            ) : (
              <>
                <Link to="/login" className="flex-1"><Button variant="outline" size="sm" className="w-full">{t("nav.login")}</Button></Link>
                <Link to="/signup" className="flex-1"><Button size="sm" className="w-full">{t("nav.signup")}</Button></Link>
              </>
            )}
          </div>
          <div className="pt-2"><LanguageSwitcher /></div>
        </div>
      )}
    </header>
  );
}
