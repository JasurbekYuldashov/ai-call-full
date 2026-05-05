import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

type Org = {
  id: number;
  name: string;
  slug: string;
  locale: string;
  status: string;
  is_email_verified: boolean;
  user_count: number;
  call_count: number;
  created_at: string;
};
type Page<T> = { items: T[]; total: number; page: number; page_size: number };

export function AdminOrgsPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);

  const { data } = useQuery<Page<Org>>({
    queryKey: ["admin-orgs", q, page],
    queryFn: async () => (await api.get<Page<Org>>("/admin/organizations", { params: { q, page, page_size: 50 } })).data,
  });

  const setStatus = useMutation({
    mutationFn: async ({ id, status, reason }: { id: number; status: string; reason?: string }) =>
      (await api.patch(`/admin/organizations/${id}`, { status, reason })).data,
    onSuccess: () => {
      toast.success("Updated");
      qc.invalidateQueries({ queryKey: ["admin-orgs"] });
    },
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Organizations</h1>
        <Input className="max-w-xs" placeholder="Search…" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
      </div>
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-muted/40">
            <tr>
              <th className="px-3 py-2 text-left">Name</th>
              <th className="px-3 py-2 text-left">Slug</th>
              <th className="px-3 py-2 text-left">Status</th>
              <th className="px-3 py-2 text-right">Users</th>
              <th className="px-3 py-2 text-right">Calls</th>
              <th className="px-3 py-2 text-right">Action</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((o) => (
              <tr key={o.id} className="border-t">
                <td className="px-3 py-2 font-medium">{o.name}</td>
                <td className="px-3 py-2 text-muted-foreground">{o.slug}</td>
                <td className="px-3 py-2">
                  {o.status === "active" && <Badge>active</Badge>}
                  {o.status === "pending" && <Badge variant="secondary">pending</Badge>}
                  {o.status === "suspended" && <Badge variant="destructive">suspended</Badge>}
                </td>
                <td className="px-3 py-2 text-right">{o.user_count}</td>
                <td className="px-3 py-2 text-right">{o.call_count}</td>
                <td className="px-3 py-2 text-right space-x-2">
                  {o.status !== "suspended" ? (
                    <Button size="sm" variant="destructive" onClick={() => {
                      const reason = prompt("Reason?") ?? "";
                      setStatus.mutate({ id: o.id, status: "suspended", reason });
                    }}>Suspend</Button>
                  ) : (
                    <Button size="sm" variant="outline" onClick={() => setStatus.mutate({ id: o.id, status: "active" })}>Reactivate</Button>
                  )}
                </td>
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
