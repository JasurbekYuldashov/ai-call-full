import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

type User = {
  id: number;
  email: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  is_email_verified: boolean;
  organization_id: number | null;
  organization_name: string | null;
  last_login_at: string | null;
  created_at: string;
};
type Page<T> = { items: T[]; total: number; page: number; page_size: number };

export function AdminUsersPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);

  const { data } = useQuery<Page<User>>({
    queryKey: ["admin-users", q, page],
    queryFn: async () => (await api.get<Page<User>>("/admin/users", { params: { q, page, page_size: 50 } })).data,
  });

  const toggle = useMutation({
    mutationFn: async (u: User) => (await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Users</h1>
        <Input className="max-w-xs" placeholder="Search…" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
      </div>
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-muted/40">
            <tr>
              <th className="px-3 py-2 text-left">Email</th>
              <th className="px-3 py-2 text-left">Name</th>
              <th className="px-3 py-2 text-left">Org</th>
              <th className="px-3 py-2 text-left">Role</th>
              <th className="px-3 py-2 text-left">Status</th>
              <th className="px-3 py-2 text-right">Action</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((u) => (
              <tr key={u.id} className="border-t">
                <td className="px-3 py-2">{u.email}</td>
                <td className="px-3 py-2">{u.full_name ?? "—"}</td>
                <td className="px-3 py-2 text-muted-foreground">{u.organization_name ?? "—"}</td>
                <td className="px-3 py-2"><Badge variant="secondary">{u.role}</Badge></td>
                <td className="px-3 py-2">
                  {u.is_active ? <Badge>active</Badge> : <Badge variant="destructive">disabled</Badge>}
                  {!u.is_email_verified && <Badge variant="secondary" className="ml-1">unverified</Badge>}
                </td>
                <td className="px-3 py-2 text-right">
                  <Button size="sm" variant="outline" onClick={() => toggle.mutate(u)}>
                    {u.is_active ? "Disable" : "Enable"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center gap-2 justify-end">
        <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</Button>
        <span className="text-sm">{page} / {Math.max(1, Math.ceil((data?.total ?? 0) / 50))}</span>
        <Button size="sm" variant="outline" disabled={(data?.items.length ?? 0) < 50} onClick={() => setPage(page + 1)}>Next</Button>
      </div>
    </div>
  );
}
