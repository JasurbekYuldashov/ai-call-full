import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Phone, Plus, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { NewCallDialog } from "@/features/calls/NewCallDialog";
import api from "@/lib/api";

type Agent = {
  id: number;
  name: string;
  description: string | null;
  is_active: boolean;
  flow_id: number | null;
  updated_at: string;
};

type Page = { items: Agent[]; total: number };

export function AgentsPage() {
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["agents"],
    queryFn: async () => (await api.get<Page>("/agents")).data,
  });

  const create = useMutation({
    mutationFn: async () => {
      const r = await api.post<Agent>("/agents", { name: "Yangi agent", system_prompt: "" });
      return r.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
      toast.success("Agent yaratildi");
    },
  });

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/agents/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
      toast.success("O'chirildi");
    },
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Agentlar</h1>
        <div className="flex gap-2">
          <NewCallDialog />
          <Button onClick={() => create.mutate()}>
            <Plus className="mr-1 h-4 w-4" />
            Yangi agent
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
        {isLoading && <div className="text-sm text-muted-foreground">Yuklanmoqda…</div>}
        {data?.items.map((a) => (
          <Card key={a.id} className="transition hover:shadow-md">
            <CardHeader className="flex flex-row items-start justify-between gap-2 space-y-0">
              <CardTitle className="text-base">
                <Link to={`/app/agents/${a.id}`} className="hover:underline">
                  {a.name}
                </Link>
              </CardTitle>
              <Badge variant={a.is_active ? "success" : "secondary"}>
                {a.is_active ? "active" : "off"}
              </Badge>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-muted-foreground">
              <div className="line-clamp-2">{a.description || "—"}</div>
              <div className="flex items-center justify-between text-xs">
                <span>Flow: {a.flow_id ?? "—"}</span>
                <div className="flex gap-1">
                  <NewCallDialog
                    agentId={a.id}
                    trigger={
                      <Button size="sm" variant="outline" className="h-7">
                        <Phone className="mr-1 h-3 w-3" />
                        Call
                      </Button>
                    }
                  />
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7"
                    onClick={() => del.mutate(a.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
