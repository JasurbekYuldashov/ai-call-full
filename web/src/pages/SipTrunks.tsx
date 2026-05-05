import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plug, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import api from "@/lib/api";

type Trunk = {
  id: number;
  name: string;
  host: string;
  port: number;
  username: string;
  transport: string;
  is_active: boolean;
  last_test_status: string;
  last_test_error: string | null;
  last_test_at: string | null;
};

type Form = {
  name: string;
  host: string;
  port: number;
  username: string;
  password: string;
  transport: string;
};

const empty: Form = { name: "", host: "", port: 5060, username: "", password: "", transport: "udp" };

export function SipTrunksPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Trunk | null>(null);
  const [form, setForm] = useState<Form>(empty);

  const { data = [], isLoading } = useQuery<Trunk[]>({
    queryKey: ["sip-trunks"],
    queryFn: async () => (await api.get<Trunk[]>("/sip-trunks")).data,
  });

  const save = useMutation({
    mutationFn: async () => {
      if (editing) {
        const payload: any = { ...form };
        if (!payload.password) delete payload.password;
        return (await api.patch(`/sip-trunks/${editing.id}`, payload)).data;
      }
      return (await api.post("/sip-trunks", form)).data;
    },
    onSuccess: () => {
      toast.success(t("common.save"));
      setOpen(false);
      setEditing(null);
      setForm(empty);
      qc.invalidateQueries({ queryKey: ["sip-trunks"] });
    },
  });

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/sip-trunks/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sip-trunks"] }),
  });

  const test = useMutation({
    mutationFn: async (id: number) => (await api.post(`/sip-trunks/${id}/test`)).data,
    onSuccess: (d: { ok: boolean; message: string }) => {
      if (d.ok) toast.success(t("onboarding.sip_test_ok"));
      else toast.error(`${t("onboarding.sip_test_fail")}: ${d.message}`);
      qc.invalidateQueries({ queryKey: ["sip-trunks"] });
    },
  });

  const openCreate = () => {
    setEditing(null);
    setForm(empty);
    setOpen(true);
  };
  const openEdit = (trk: Trunk) => {
    setEditing(trk);
    setForm({
      name: trk.name, host: trk.host, port: trk.port,
      username: trk.username, password: "", transport: trk.transport,
    });
    setOpen(true);
  };

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">SIP Trunks</h1>
        <Button onClick={openCreate}><Plus className="h-4 w-4 mr-2" />{t("common.create")}</Button>
      </div>

      {isLoading ? (
        <div>{t("common.loading")}</div>
      ) : (
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-muted/40">
              <tr>
                <th className="px-4 py-2 text-left">Name</th>
                <th className="px-4 py-2 text-left">Host</th>
                <th className="px-4 py-2 text-left">User</th>
                <th className="px-4 py-2 text-left">Status</th>
                <th className="px-4 py-2 text-right">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {data.map((trk) => (
                <tr key={trk.id} className="border-t">
                  <td className="px-4 py-2 font-medium">{trk.name}</td>
                  <td className="px-4 py-2 text-muted-foreground">{trk.host}:{trk.port}</td>
                  <td className="px-4 py-2 text-muted-foreground">{trk.username}</td>
                  <td className="px-4 py-2">
                    {trk.last_test_status === "ok" && <Badge>OK</Badge>}
                    {trk.last_test_status === "failed" && <Badge variant="destructive" title={trk.last_test_error ?? ""}>FAIL</Badge>}
                    {trk.last_test_status === "unknown" && <Badge variant="secondary">—</Badge>}
                  </td>
                  <td className="px-4 py-2 text-right space-x-2">
                    <Button size="sm" variant="ghost" onClick={() => test.mutate(trk.id)} disabled={test.isPending}>
                      <Plug className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => openEdit(trk)}>
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => { if (confirm("?")) del.mutate(trk.id); }}>
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </td>
                </tr>
              ))}
              {!data.length && (
                <tr><td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">—</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? t("common.edit") : t("common.create")} SIP Trunk</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div className="space-y-2"><Label>Name</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2 space-y-2"><Label>Host</Label><Input value={form.host} onChange={(e) => setForm({ ...form, host: e.target.value })} /></div>
              <div className="space-y-2"><Label>Port</Label><Input type="number" value={form.port} onChange={(e) => setForm({ ...form, port: Number(e.target.value) })} /></div>
            </div>
            <div className="space-y-2"><Label>Username</Label><Input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} /></div>
            <div className="space-y-2"><Label>Password {editing && <span className="text-xs text-muted-foreground">({t("common.edit")})</span>}</Label><Input type="password" placeholder={editing ? "***" : ""} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>{t("common.cancel")}</Button>
            <Button onClick={() => save.mutate()} disabled={save.isPending}>{t("common.save")}</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
