import { useQuery } from "@tanstack/react-query";
import { format } from "date-fns";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { NewCallDialog } from "@/features/calls/NewCallDialog";
import api from "@/lib/api";
import { formatDuration } from "@/lib/utils";

type Call = {
  id: number;
  external_id: string;
  agent_id: number;
  phone: string;
  status: string;
  duration_sec: number | null;
  cost_usd: number;
  created_at: string;
};

type Page = { items: Call[]; total: number };

const statusVariant: Record<string, "default" | "success" | "warning" | "destructive" | "secondary"> = {
  queued: "secondary",
  dialing: "warning",
  ringing: "warning",
  in_progress: "warning",
  completed: "success",
  failed: "destructive",
  no_answer: "secondary",
  busy: "secondary",
  cancelled: "secondary",
};

export function CallsPage() {
  const { data } = useQuery({
    queryKey: ["calls"],
    queryFn: async () => (await api.get<Page>("/calls")).data,
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Qo'ng'iroqlar tarixi</h1>
        <NewCallDialog />
      </div>
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/30 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-2">ID</th>
                <th className="px-4 py-2">Telefon</th>
                <th className="px-4 py-2">Agent</th>
                <th className="px-4 py-2">Holat</th>
                <th className="px-4 py-2">Davomiyligi</th>
                <th className="px-4 py-2">Narx</th>
                <th className="px-4 py-2">Vaqt</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((c) => (
                <tr key={c.id} className="border-b hover:bg-muted/20">
                  <td className="px-4 py-2 font-mono text-xs">{c.external_id}</td>
                  <td className="px-4 py-2 font-mono">{c.phone}</td>
                  <td className="px-4 py-2">#{c.agent_id}</td>
                  <td className="px-4 py-2">
                    <Badge variant={statusVariant[c.status] ?? "secondary"}>{c.status}</Badge>
                  </td>
                  <td className="px-4 py-2">{formatDuration(c.duration_sec)}</td>
                  <td className="px-4 py-2">${c.cost_usd.toFixed(4)}</td>
                  <td className="px-4 py-2 text-xs text-muted-foreground">
                    {format(new Date(c.created_at), "yyyy-MM-dd HH:mm")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
