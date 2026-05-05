import { LogOut, Moon, Sun } from "lucide-react";

import { LanguageSwitcher } from "@/components/common/LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/stores/auth";
import { applyTheme, useThemeStore } from "@/stores/theme";

export function Topbar() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const { theme, setTheme } = useThemeStore();

  return (
    <header className="flex h-14 items-center justify-end gap-3 border-b bg-card/40 px-4">
      <LanguageSwitcher />
      {user?.organization && (
        <div className="text-xs text-muted-foreground hidden md:block">
          {user.organization.name}
        </div>
      )}
      <Button
        variant="ghost"
        size="icon"
        onClick={() => {
          const next = theme === "dark" ? "light" : "dark";
          setTheme(next);
          applyTheme(next);
        }}
      >
        {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      </Button>
      <div className="text-right text-sm">
        <div className="font-medium">{user?.full_name ?? user?.email}</div>
        <div className="text-xs text-muted-foreground">{user?.role}</div>
      </div>
      <Button variant="ghost" size="icon" onClick={logout}>
        <LogOut className="h-4 w-4" />
      </Button>
    </header>
  );
}
