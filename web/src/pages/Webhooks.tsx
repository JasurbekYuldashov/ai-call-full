import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import api from "@/lib/api";

type Webhook = {
  id: number;
  name: string;
  url: string;
  events: string[];
  is_active: boolean;
};

export function WebhooksPage() {
  const qc = useQueryClient();

  const { data } = useQuery({
    queryKey: ["webhooks"],
    queryFn: async () => (await api.get<Webhook[]>("/webhooks")).data,
  });

  const create = useMutation({
    mutationFn: async () =>
      (await api.post<Webhook>("/webhooks", {
        name: "Yangi webhook",
        url: "https://example.com/hook",
        events: ["call.ended"],
      })).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["webhooks"] });
      toast.success("Yaratildi");
    },
  });

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/webhooks/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["webhooks"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Webhooklar</h1>
        <Button onClick={() => create.mutate()}>
          <Plus className="mr-1 h-4 w-4" /> Yangi
        </Button>
      </div>
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/30 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-2">Nom</th>
                <th className="px-4 py-2">URL</th>
                <th className="px-4 py-2">Eventlar</th>
                <th className="px-4 py-2">Holat</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {data?.map((w) => (
                <tr key={w.id} className="border-b hover:bg-muted/20">
                  <td className="px-4 py-2">{w.name}</td>
                  <td className="px-4 py-2 font-mono text-xs">{w.url}</td>
                  <td className="px-4 py-2">
                    {w.events.map((e) => (
                      <Badge key={e} variant="secondary" className="mr-1">
                        {e}
                      </Badge>
                    ))}
                  </td>
                  <td className="px-4 py-2">
                    <Badge variant={w.is_active ? "success" : "secondary"}>
                      {w.is_active ? "active" : "off"}
                    </Badge>
                  </td>
                  <td className="px-4 py-2">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      onClick={() => del.mutate(w.id)}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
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
