/**
 * Yangi qo'ng'iroq dialogi — har joydan ishlatish mumkin.
 * Agent va telefon raqam tanlanadi, ixtiyoriy context (JSON) qo'shiladi.
 */
import { useMutation, useQuery } from "@tanstack/react-query";
import { Phone } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import api from "@/lib/api";

type Agent = { id: number; name: string };
type AgentPage = { items: Agent[] };

type Props = {
  agentId?: number;       // agar agent oldindan tanlangan bo'lsa
  phone?: string;          // contact card'dan kelganida
  contactId?: number;
  context?: Record<string, unknown>;
  trigger?: React.ReactNode;
};

export function NewCallDialog({ agentId, phone: initialPhone, contactId, context, trigger }: Props) {
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const [selAgent, setSelAgent] = useState<number | "">(agentId ?? "");
  const [phone, setPhone] = useState(initialPhone ?? "");
  const [ctxJson, setCtxJson] = useState(
    context ? JSON.stringify(context, null, 2) : "{}",
  );

  const { data: agents } = useQuery({
    queryKey: ["agents-min"],
    enabled: open && !agentId,
    queryFn: async () => (await api.get<AgentPage>("/agents")).data,
  });

  useEffect(() => {
    if (open && !selAgent && agents?.items[0]) setSelAgent(agents.items[0].id);
  }, [open, selAgent, agents]);

  const start = useMutation({
    mutationFn: async () => {
      let ctx: Record<string, unknown> = {};
      try {
        ctx = JSON.parse(ctxJson || "{}");
      } catch {
        throw new Error("JSON xato — context noto'g'ri formatda");
      }
      return (
        await api.post("/calls", {
          agent_id: selAgent,
          phone: phone.trim(),
          contact_id: contactId,
          context: ctx,
        })
      ).data as { id: number; external_id: string; status: string };
    },
    onSuccess: (call) => {
      toast.success(`Qo'ng'iroq queued: #${call.id}`);
      setOpen(false);
      // Foydalanuvchini Jonli sahifaga jonli kuzatish uchun yo'naltiramiz
      nav("/app/live");
    },
    onError: (e: Error) => toast.error(e.message || "Xato"),
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {trigger ?? (
          <Button>
            <Phone className="mr-1 h-4 w-4" /> Yangi qo'ng'iroq
          </Button>
        )}
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Yangi qo'ng'iroq</DialogTitle>
          <DialogDescription>
            Bot agentni tanlang va telefon raqamni kiriting. Bot SIP orqali
            qo'ng'iroq qiladi va suhbatni yuritadi.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          {!agentId && (
            <div className="space-y-1.5">
              <Label className="text-xs">Agent</Label>
              <select
                value={selAgent}
                onChange={(e) => setSelAgent(Number(e.target.value))}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              >
                {agents?.items.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="space-y-1.5">
            <Label className="text-xs">Telefon raqam</Label>
            <Input
              placeholder="945667725"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              autoFocus
            />
            <p className="text-xs text-muted-foreground">
              SIP orqali shu raqamga qo'ng'iroq ketadi.
            </p>
          </div>

          <div className="space-y-1.5">
            <Label className="text-xs">Context (ixtiyoriy, JSON)</Label>
            <Textarea
              rows={6}
              className="font-mono text-xs"
              value={ctxJson}
              onChange={(e) => setCtxJson(e.target.value)}
              placeholder='{"name": "Timur", "absent_count": 5}'
            />
            <p className="text-xs text-muted-foreground">
              Bot bu ma'lumotlardan suhbatda foydalanadi (system prompt'ga
              qo'shiladi).
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Bekor
          </Button>
          <Button
            disabled={!selAgent || !phone.trim() || start.isPending}
            onClick={() => start.mutate()}
          >
            {start.isPending ? "Boshlanmoqda…" : "Qo'ng'iroq qilish"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
