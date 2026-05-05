import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Phone, Plus, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { NewCallDialog } from "@/features/calls/NewCallDialog";
import api from "@/lib/api";

type Contact = {
  id: number;
  full_name: string | null;
  phone: string;
  email: string | null;
  tags: string[];
};

type Page = { items: Contact[]; total: number };

export function ContactsPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["contacts", q],
    queryFn: async () => (await api.get<Page>("/contacts", { params: { q } })).data,
  });

  const importCsv = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return (await api.post("/contacts/import-csv", fd)).data as { created: number; skipped: number };
    },
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["contacts"] });
      toast.success(`Import: ${r.created} yangi, ${r.skipped} o'tkazildi`);
    },
    onError: () => toast.error("Import xato"),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Kontaktlar</h1>
        <div className="flex gap-2">
          <Input
            placeholder="Qidirish (ism / raqam)"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            className="w-72"
          />
          <Button variant="outline" onClick={() => fileRef.current?.click()}>
            <Upload className="mr-1 h-4 w-4" /> CSV import
          </Button>
          <Button>
            <Plus className="mr-1 h-4 w-4" /> Yangi
          </Button>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) importCsv.mutate(f);
              e.currentTarget.value = "";
            }}
          />
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Jami: {data?.total ?? 0}
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b bg-muted/30 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-2">Ism</th>
                <th className="px-4 py-2">Telefon</th>
                <th className="px-4 py-2">Email</th>
                <th className="px-4 py-2">Tags</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {isLoading && (
                <tr>
                  <td className="px-4 py-3 text-muted-foreground" colSpan={5}>
                    Yuklanmoqda…
                  </td>
                </tr>
              )}
              {data?.items.map((c) => (
                <tr key={c.id} className="border-b hover:bg-muted/20">
                  <td className="px-4 py-2">{c.full_name ?? "—"}</td>
                  <td className="px-4 py-2 font-mono">{c.phone}</td>
                  <td className="px-4 py-2 text-muted-foreground">{c.email ?? "—"}</td>
                  <td className="px-4 py-2">
                    {c.tags.map((t) => (
                      <Badge key={t} variant="secondary" className="mr-1">
                        {t}
                      </Badge>
                    ))}
                  </td>
                  <td className="px-4 py-2 text-right">
                    <NewCallDialog
                      phone={c.phone}
                      contactId={c.id}
                      context={{
                        name: c.full_name,
                        email: c.email,
                      }}
                      trigger={
                        <Button size="sm" variant="outline" className="h-7">
                          <Phone className="mr-1 h-3 w-3" /> Call
                        </Button>
                      }
                    />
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
