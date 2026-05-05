import {
  Activity,
  BookOpen,
  Bot,
  ContactRound,
  GitBranch,
  History,
  Key,
  LayoutDashboard,
  Phone,
  Plug,
  Settings,
  Webhook,
} from "lucide-react";
import { NavLink } from "react-router-dom";

import { cn } from "@/lib/utils";

const items = [
  { to: "/app",            label: "Dashboard",     icon: LayoutDashboard, end: true },
  { to: "/app/agents",     label: "Agentlar",      icon: Bot },
  { to: "/app/flows",      label: "Flow editor",   icon: GitBranch },
  { to: "/app/knowledge",  label: "Bilim bazasi",  icon: BookOpen },
  { to: "/app/contacts",   label: "Kontaktlar",    icon: ContactRound },
  { to: "/app/campaigns",  label: "Kampaniyalar",  icon: Phone },
  { to: "/app/calls",      label: "Qongiroqlar",   icon: History },
  { to: "/app/live",       label: "Jonli",         icon: Activity },
  { to: "/app/sip-trunks", label: "SIP Trunks",    icon: Plug },
  { to: "/app/webhooks",   label: "Webhooklar",    icon: Webhook },
  { to: "/app/api-keys",   label: "API kalitlar",  icon: Key },
  { to: "/app/settings",   label: "Sozlamalar",    icon: Settings },
];

export function Sidebar() {
  return (
    <aside className="hidden w-60 shrink-0 border-r bg-card md:flex md:flex-col">
      <div className="flex h-14 items-center border-b px-4">
        <span className="text-lg font-semibold tracking-tight">AI Call</span>
      </div>
      <nav className="flex-1 space-y-1 p-2 overflow-auto">
        {items.map((it) => (
          <NavLink
            key={it.to}
            to={it.to}
            end={it.end}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground",
              )
            }
          >
            <it.icon className="h-4 w-4" />
            {it.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
