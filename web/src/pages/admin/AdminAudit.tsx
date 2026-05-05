import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

type Audit = {
  id: number;
  organization_id: number | null;
  user_id: number | null;
  action: string;
  resource_type: string;
  resource_id: number | null;
  ip_address: string | null;
  meta: Record<string, unknown>;
  created_at: string;
};
type Page<T> = { items: T[]; total: number; page: number; page_size: number };

export function AdminAuditPage() {
  const [page, setPage] = useState(1);
  const [action, setAction] = useState("");

  const { data } = useQuery<Page<Audit>>({
    queryKey: ["admin-audit", page, action],
    queryFn: async () => (await api.get<Page<Audit>>("/admin/audit", {
      params: { page, page_size: 50, action: action || undefined },
    })).data,
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Audit Log</h1>
        <Input className="max-w-xs" placeholder="action" value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }} />
      </div>
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-muted/40">
            <tr>
              <th className="px-3 py-2 text-left">Time</th>
              <th className="px-3 py-2 text-left">User</th>
              <th className="px-3 py-2 text-left">Org</th>
              <th className="px-3 py-2 text-left">Action</th>
              <th className="px-3 py-2 text-left">Resource</th>
              <th className="px-3 py-2 text-left">IP</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((a) => (
              <tr key={a.id} className="border-t">
                <td className="px-3 py-2 text-xs text-muted-foreground whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</td>
                <td className="px-3 py-2 text-xs">{a.user_id ?? "—"}</td>
                <td className="px-3 py-2 text-xs">{a.organization_id ?? "—"}</td>
                <td className="px-3 py-2"><Badge variant="secondary">{a.action}</Badge></td>
                <td className="px-3 py-2 text-xs">{a.resource_type}#{a.resource_id ?? ""}</td>
                <td className="px-3 py-2 text-xs text-muted-foreground">{a.ip_address ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center gap-2 justify-end">
        <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</Button>
        <span className="text-sm">{page}</span>
        <Button size="sm" variant="outline" disabled={(data?.items.length ?? 0) < 50} onClick={() => setPage(page + 1)}>Next</Button>
      </div>
    </div>
  );
}
