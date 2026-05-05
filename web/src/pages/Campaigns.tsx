import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pause, Play } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import api from "@/lib/api";

type Campaign = {
  id: number;
  name: string;
  agent_id: number;
  contact_list_id: number;
  status: string;
  parallel_limit: number;
  total: number;
  completed: number;
  failed: number;
};

export function CampaignsPage() {
  const qc = useQueryClient();

  const { data } = useQuery({
    queryKey: ["campaigns"],
    queryFn: async () => (await api.get<Campaign[]>("/campaigns")).data,
  });

  const action = useMutation({
    mutationFn: async ({ id, op }: { id: number; op: "start" | "pause" }) =>
      (await api.post(`/campaigns/${id}/${op}`)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["campaigns"] });
      toast.success("OK");
    },
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Kampaniyalar</h1>
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/30 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-2">Nom</th>
                <th className="px-4 py-2">Agent</th>
                <th className="px-4 py-2">List</th>
                <th className="px-4 py-2">Holat</th>
                <th className="px-4 py-2">Progress</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {data?.map((c) => (
                <tr key={c.id} className="border-b hover:bg-muted/20">
                  <td className="px-4 py-2">{c.name}</td>
                  <td className="px-4 py-2">#{c.agent_id}</td>
                  <td className="px-4 py-2">#{c.contact_list_id}</td>
                  <td className="px-4 py-2">
                    <Badge>{c.status}</Badge>
                  </td>
                  <td className="px-4 py-2">
                    {c.completed} / {c.total}{" "}
                    {c.failed > 0 && (
                      <span className="text-destructive">({c.failed} fail)</span>
                    )}
                  </td>
                  <td className="px-4 py-2">
                    {c.status === "running" ? (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => action.mutate({ id: c.id, op: "pause" })}
                      >
                        <Pause className="mr-1 h-3 w-3" /> Pause
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        onClick={() => action.mutate({ id: c.id, op: "start" })}
                      >
                        <Play className="mr-1 h-3 w-3" /> Start
                      </Button>
                    )}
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
