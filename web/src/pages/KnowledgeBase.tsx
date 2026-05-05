import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import api from "@/lib/api";

type KB = { id: number; name: string; description: string | null; embedding_model: string };
type Doc = { id: number; kb_id: number; title: string; source: string | null; content: string };

export function KnowledgeBasePage() {
  const qc = useQueryClient();
  const [activeKb, setActiveKb] = useState<number | null>(null);

  const { data: kbs } = useQuery({
    queryKey: ["kbs"],
    queryFn: async () => (await api.get<KB[]>("/knowledge")).data,
  });

  const { data: docs } = useQuery({
    enabled: !!activeKb,
    queryKey: ["kb-docs", activeKb],
    queryFn: async () =>
      (await api.get<Doc[]>(`/knowledge/${activeKb}/documents`)).data,
  });

  const createKb = useMutation({
    mutationFn: async () =>
      (await api.post<KB>("/knowledge", { name: "Yangi KB" })).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["kbs"] });
      toast.success("KB yaratildi");
    },
  });

  const [docTitle, setDocTitle] = useState("");
  const [docContent, setDocContent] = useState("");

  const addDoc = useMutation({
    mutationFn: async () =>
      (await api.post<Doc>(`/knowledge/${activeKb}/documents`, {
        kb_id: activeKb, title: docTitle, content: docContent,
      })).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["kb-docs", activeKb] });
      toast.success("Hujjat qo'shildi");
      setDocTitle(""); setDocContent("");
    },
  });

  const delDoc = useMutation({
    mutationFn: async (id: number) => api.delete(`/knowledge/documents/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["kb-docs", activeKb] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Bilim bazasi</h1>
        <Button onClick={() => createKb.mutate()}>
          <Plus className="mr-1 h-4 w-4" /> Yangi KB
        </Button>
      </div>

      <div className="flex flex-wrap gap-2">
        {kbs?.map((k) => (
          <Button
            key={k.id}
            size="sm"
            variant={activeKb === k.id ? "default" : "outline"}
            onClick={() => setActiveKb(k.id)}
          >
            {k.name}
          </Button>
        ))}
      </div>

      {activeKb && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Yangi hujjat</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <Label className="text-xs">Sarlavha</Label>
                <Input value={docTitle} onChange={(e) => setDocTitle(e.target.value)} />
              </div>
              <div>
                <Label className="text-xs">Matn</Label>
                <Textarea
                  rows={8}
                  value={docContent}
                  onChange={(e) => setDocContent(e.target.value)}
                />
              </div>
              <Button
                disabled={!docTitle || !docContent || addDoc.isPending}
                onClick={() => addDoc.mutate()}
              >
                Qo'shish
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Hujjatlar ({docs?.length ?? 0})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {docs?.map((d) => (
                <div key={d.id} className="flex items-start justify-between rounded-md border p-2">
                  <div className="min-w-0 flex-1">
                    <div className="font-medium">{d.title}</div>
                    <div className="line-clamp-2 text-xs text-muted-foreground">
                      {d.content}
                    </div>
                  </div>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="h-7 w-7"
                    onClick={() => delDoc.mutate(d.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
