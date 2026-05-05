import { useQuery } from "@tanstack/react-query";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import api from "@/lib/api";

type Provider = {
  id: number;
  name: string;
  type: "stt" | "llm" | "tts" | "sip";
  vendor: string;
  is_default: boolean;
  is_active: boolean;
};

const typeLabels: Record<string, string> = {
  stt: "Speech-to-Text",
  llm: "Language Model",
  tts: "Text-to-Speech",
  sip: "SIP Trunk",
};

export function SettingsPage() {
  const { data } = useQuery({
    queryKey: ["providers"],
    queryFn: async () => (await api.get<Provider[]>("/providers")).data,
  });

  const grouped = (data ?? []).reduce<Record<string, Provider[]>>((acc, p) => {
    (acc[p.type] ??= []).push(p);
    return acc;
  }, {});

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Sozlamalar</h1>
      {Object.entries(typeLabels).map(([type, label]) => (
        <Card key={type}>
          <CardHeader>
            <CardTitle>{label}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(grouped[type] ?? []).length === 0 && (
              <div className="text-sm text-muted-foreground">Provayder qo'shilmagan</div>
            )}
            {grouped[type]?.map((p) => (
              <div
                key={p.id}
                className="flex items-center justify-between rounded-md border p-3"
              >
                <div>
                  <div className="font-medium">{p.name}</div>
                  <div className="text-xs text-muted-foreground">
                    Vendor: {p.vendor}
                  </div>
                </div>
                <div className="flex gap-2">
                  {p.is_default && <Badge variant="secondary">default</Badge>}
                  <Badge variant={p.is_active ? "success" : "secondary"}>
                    {p.is_active ? "active" : "off"}
                  </Badge>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
