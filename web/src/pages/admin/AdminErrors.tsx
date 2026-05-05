import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

type ErrLog = {
  id: number;
  organization_id: number | null;
  user_id: number | null;
  level: string;
  source: string;
  message: string;
  stack_trace: string | null;
  request_path: string | null;
  request_method: string | null;
  request_id: string | null;
  created_at: string;
};
type Page<T> = { items: T[]; total: number; page: number; page_size: number };

export function AdminErrorsPage() {
  const [page, setPage] = useState(1);
  const [level, setLevel] = useState("");
  const [orgId, setOrgId] = useState("");
  const [active, setActive] = useState<ErrLog | null>(null);

  const { data } = useQuery<Page<ErrLog>>({
    queryKey: ["admin-errors", page, level, orgId],
    queryFn: async () => (await api.get<Page<ErrLog>>("/admin/errors", {
      params: { page, page_size: 50, level: level || undefined, organization_id: orgId || undefined },
    })).data,
  });

  const badge = (lvl: string) => {
    const v = lvl === "critical" || lvl === "error" ? "destructive" : lvl === "warning" ? "secondary" : "outline";
    return <Badge variant={v as any}>{lvl}</Badge>;
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">Errors</h1>
        <div className="flex gap-2">
          <Input className="w-32" placeholder="level" value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} />
          <Input className="w-32" placeholder="org id" value={orgId} onChange={(e) => { setOrgId(e.target.value); setPage(1); }} />
        </div>
      </div>
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-muted/40">
            <tr>
              <th className="px-3 py-2 text-left">Time</th>
              <th className="px-3 py-2 text-left">Level</th>
              <th className="px-3 py-2 text-left">Source</th>
              <th className="px-3 py-2 text-left">Org</th>
              <th className="px-3 py-2 text-left">Message</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((e) => (
              <tr key={e.id} className="border-t hover:bg-muted/30 cursor-pointer" onClick={() => setActive(e)}>
                <td className="px-3 py-2 text-xs text-muted-foreground whitespace-nowrap">{new Date(e.created_at).toLocaleString()}</td>
                <td className="px-3 py-2">{badge(e.level)}</td>
                <td className="px-3 py-2 text-xs">{e.source}</td>
                <td className="px-3 py-2 text-xs">{e.organization_id ?? "—"}</td>
                <td className="px-3 py-2 truncate max-w-md">{e.message}</td>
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

      <Dialog open={!!active} onOpenChange={(o) => !o && setActive(null)}>
        <DialogContent className="max-w-3xl">
          <DialogHeader><DialogTitle>{active?.source}</DialogTitle></DialogHeader>
          {active && (
            <div className="space-y-3 text-sm">
              <div><strong>{active.level.toUpperCase()}</strong> · {new Date(active.created_at).toLocaleString()}</div>
              <div><code className="text-xs">{active.request_method} {active.request_path}</code> · req: <code>{active.request_id}</code></div>
              <div className="font-medium">{active.message}</div>
              {active.stack_trace && (
                <pre className="text-xs bg-muted p-3 rounded overflow-auto max-h-96 whitespace-pre-wrap">{active.stack_trace}</pre>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
