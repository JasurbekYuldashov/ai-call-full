import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

type Key = {
  id: number;
  name: string;
  key_prefix: string;
  scopes: string[];
  is_active: boolean;
};
type Created = Key & { plaintext: string };

export function ApiKeysPage() {
  const qc = useQueryClient();
  const [newName, setNewName] = useState("");
  const [created, setCreated] = useState<string | null>(null);

  const { data } = useQuery({
    queryKey: ["api-keys"],
    queryFn: async () => (await api.get<Key[]>("/api-keys")).data,
  });

  const create = useMutation({
    mutationFn: async () =>
      (await api.post<Created>("/api-keys", { name: newName, scopes: [] })).data,
    onSuccess: (k) => {
      qc.invalidateQueries({ queryKey: ["api-keys"] });
      setCreated(k.plaintext);
      setNewName("");
    },
  });

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/api-keys/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["api-keys"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">API kalitlar</h1>

      <Card>
        <CardContent className="flex gap-2 p-3">
          <Input
            placeholder="Nom (masalan, LMS)"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <Button disabled={!newName} onClick={() => create.mutate()}>
            <Plus className="mr-1 h-4 w-4" /> Yaratish
          </Button>
        </CardContent>
      </Card>

      {created && (
        <Card className="border-amber-300 bg-amber-50 dark:border-amber-700 dark:bg-amber-950/30">
          <CardContent className="space-y-2 p-3">
            <div className="text-sm font-medium">
              Yangi kalit (FAQAT 1 marta ko'rsatiladi):
            </div>
            <div className="flex items-center gap-2">
              <code className="flex-1 break-all rounded bg-background p-2 font-mono text-xs">
                {created}
              </code>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  navigator.clipboard.writeText(created);
                  toast.success("Nusxa olindi");
                }}
              >
                <Copy className="mr-1 h-3.5 w-3.5" /> Nusxa
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setCreated(null)}>
                Yopish
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/30 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-2">Nom</th>
                <th className="px-4 py-2">Prefix</th>
                <th className="px-4 py-2">Scopes</th>
                <th className="px-4 py-2">Holat</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {data?.map((k) => (
                <tr key={k.id} className="border-b hover:bg-muted/20">
                  <td className="px-4 py-2">{k.name}</td>
                  <td className="px-4 py-2 font-mono text-xs">{k.key_prefix}…</td>
                  <td className="px-4 py-2">
                    {k.scopes.length === 0 && (
                      <span className="text-muted-foreground">all</span>
                    )}
                    {k.scopes.map((s) => (
                      <Badge key={s} variant="secondary" className="mr-1">
                        {s}
                      </Badge>
                    ))}
                  </td>
                  <td className="px-4 py-2">
                    <Badge variant={k.is_active ? "success" : "secondary"}>
                      {k.is_active ? "active" : "off"}
                    </Badge>
                  </td>
                  <td className="px-4 py-2">
                    <Button
                      size="icon"
                      variant="ghost"
                      className="h-7 w-7"
                      onClick={() => del.mutate(k.id)}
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
