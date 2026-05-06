import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import api from "@/lib/api";

type PipelineMode = "classic" | "live_hybrid" | "live_full_audio";

type TtsConfig = {
  voice?: string;
  role?: string;
  speed?: number;
};

type Agent = {
  id: number;
  name: string;
  description: string | null;
  system_prompt: string;
  greeting_text: string | null;
  is_active: boolean;
  max_call_duration_sec: number;
  flow_id: number | null;
  pipeline_mode: PipelineMode;
  live_model: string | null;
  live_voice: string | null;
  tts_config: TtsConfig;
};

const YANDEX_VOICES = ["yulduz", "nigora", "lera", "alena", "filipp", "ermil"];
const YANDEX_ROLES = ["neutral", "friendly", "good", "strict", "evil"];

const PIPELINE_OPTIONS: { value: PipelineMode; label: string; desc: string; latency: string; cost: string }[] = [
  {
    value: "classic",
    label: "Classic (STT + LLM + TTS)",
    desc: "Koyiljon STT → Gemini text → Yandex TTS. Ozbek talaffuzi mukammal, past xarajat.",
    latency: "~2-3s/turn",
    cost: "$",
  },
  {
    value: "live_hybrid",
    label: "Live Hybrid (Gemini Live STT+LLM → Yandex TTS)",
    desc: "Audio→text Gemini Live orqali, ovoz Yandex. Realtime tushunish, mukammal ozbek talaffuz.",
    latency: "~1s/turn",
    cost: "$$",
  },
  {
    value: "live_full_audio",
    label: "Live Full Audio (Gemini Live audio↔audio)",
    desc: "Toliq Gemini Live (audio in/out). Eng past latency, lekin ozbek talaffuzi nochor.",
    latency: "~500ms",
    cost: "$$$",
  },
];

const VOICE_OPTIONS = ["Aoede", "Charon", "Fenrir", "Kore", "Puck", "Zephyr"];

export function AgentEditPage() {
  const { id } = useParams();
  const nav = useNavigate();
  const qc = useQueryClient();

  const { data } = useQuery({
    queryKey: ["agent", id],
    queryFn: async () => (await api.get<Agent>(`/agents/${id}`)).data,
    enabled: !!id,
  });

  const { data: flows } = useQuery({
    queryKey: ["flows"],
    queryFn: async () =>
      (await api.get<{ id: number; name: string }[]>("/flows")).data,
  });

  const [form, setForm] = useState<Partial<Agent>>({});

  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  const save = useMutation({
    mutationFn: async () => {
      const r = await api.patch<Agent>(`/agents/${id}`, form);
      return r.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
      qc.invalidateQueries({ queryKey: ["agent", id] });
      toast.success("Saqlandi");
    },
    onError: () => toast.error("Saqlash xato"),
  });

  if (!data) return <div className="text-sm text-muted-foreground">Yuklanmoqda…</div>;

  const upd = <K extends keyof Agent>(k: K, v: Agent[K]) => setForm((f) => ({ ...f, [k]: v }));

  const tts = (form.tts_config ?? {}) as TtsConfig;
  const updTts = (k: keyof TtsConfig, v: any) =>
    setForm((f) => ({ ...f, tts_config: { ...(f.tts_config ?? {}), [k]: v } }));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">{form.name ?? "Agent"}</h1>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => nav("/app/agents")}>Orqaga</Button>
          <Button onClick={() => save.mutate()} disabled={save.isPending}>
            {save.isPending ? "Saqlanmoqda…" : "Saqlash"}
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Asosiy</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Nom</Label>
              <Input
                value={form.name ?? ""}
                onChange={(e) => upd("name", e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label>Tavsif</Label>
              <Textarea
                value={form.description ?? ""}
                onChange={(e) => upd("description", e.target.value)}
                rows={2}
              />
            </div>
            <div className="space-y-2">
              <Label>System prompt</Label>
              <Textarea
                value={form.system_prompt ?? ""}
                onChange={(e) => upd("system_prompt", e.target.value)}
                rows={10}
                className="font-mono text-xs"
              />
            </div>
            <div className="space-y-2">
              <Label>Greeting (call boshida cached audio)</Label>
              <Textarea
                value={form.greeting_text ?? ""}
                onChange={(e) => upd("greeting_text", e.target.value)}
                rows={2}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Sozlamalar</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Max davomiylik (sek)</Label>
              <Input
                type="number"
                value={form.max_call_duration_sec ?? 600}
                onChange={(e) => upd("max_call_duration_sec", Number(e.target.value))}
              />
            </div>
            <div className="space-y-2">
              <Label>Flow</Label>
              <select
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
                value={form.flow_id ?? ""}
                onChange={(e) =>
                  upd("flow_id", e.target.value ? Number(e.target.value) : null)
                }
              >
                <option value="">— biriktirilmagan —</option>
                {flows?.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} (#{f.id})
                  </option>
                ))}
              </select>
            </div>
          </CardContent>
        </Card>

        <Card className="md:col-span-3">
          <CardHeader>
            <CardTitle>Pipeline mode</CardTitle>
            <p className="text-sm text-muted-foreground">
              Audio yuritish tartibini tanlang. Latency, ovoz sifati va xarajat farq qiladi.
            </p>
          </CardHeader>
          <CardContent className="space-y-3">
            {PIPELINE_OPTIONS.map((opt) => {
              const checked = (form.pipeline_mode ?? "classic") === opt.value;
              return (
                <label
                  key={opt.value}
                  className={`flex items-start gap-3 rounded-lg border p-4 cursor-pointer transition-colors ${
                    checked ? "border-primary bg-primary/5" : "border-input hover:border-muted-foreground/40"
                  }`}
                >
                  <input
                    type="radio"
                    name="pipeline_mode"
                    value={opt.value}
                    checked={checked}
                    onChange={() => upd("pipeline_mode", opt.value)}
                    className="mt-1"
                  />
                  <div className="flex-1">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-sm">{opt.label}</span>
                      <div className="flex gap-2 text-xs">
                        <span className="px-2 py-0.5 rounded bg-muted">{opt.latency}</span>
                        <span className="px-2 py-0.5 rounded bg-muted">{opt.cost}</span>
                      </div>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">{opt.desc}</p>
                  </div>
                </label>
              );
            })}

            {(form.pipeline_mode === "live_hybrid" || form.pipeline_mode === "live_full_audio") && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t">
                <div className="space-y-2">
                  <Label>Live model</Label>
                  <Input
                    placeholder="models/gemini-3.1-flash-live-preview"
                    value={form.live_model ?? ""}
                    onChange={(e) => upd("live_model", e.target.value || null)}
                  />
                  <p className="text-xs text-muted-foreground">
                    Bo'sh qoldirilsa: <code>models/gemini-3.1-flash-live-preview</code>
                  </p>
                </div>
                {form.pipeline_mode === "live_full_audio" && (
                  <div className="space-y-2">
                    <Label>Ovoz (full audio uchun)</Label>
                    <select
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                      value={form.live_voice ?? "Aoede"}
                      onChange={(e) => upd("live_voice", e.target.value)}
                    >
                      {VOICE_OPTIONS.map((v) => (
                        <option key={v} value={v}>{v}</option>
                      ))}
                    </select>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="md:col-span-3">
          <CardHeader>
            <CardTitle>Yandex TTS (ovoz va tezlik)</CardTitle>
            <p className="text-sm text-muted-foreground">
              Bu agent uchun Yandex SpeechKit sozlamalari. Bo'sh qoldirilsa, global default ishlatiladi.
              Classic va Live Hybrid mode'larda qo'llaniladi.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Voice (ovoz)</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={tts.voice ?? ""}
                  onChange={(e) => updTts("voice", e.target.value || undefined)}
                >
                  <option value="">— global default —</option>
                  {YANDEX_VOICES.map((v) => <option key={v} value={v}>{v}</option>)}
                </select>
              </div>
              <div className="space-y-2">
                <Label>Role / Emotion</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={tts.role ?? ""}
                  onChange={(e) => updTts("role", e.target.value || undefined)}
                >
                  <option value="">— global default —</option>
                  {YANDEX_ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>
            </div>
            <div className="space-y-2">
              <Label>
                Tezlik (Speed):{" "}
                <span className="font-mono font-bold">
                  {tts.speed != null ? `${tts.speed.toFixed(2)}x` : "global default"}
                </span>
              </Label>
              <input
                type="range"
                min={0.5}
                max={2.5}
                step={0.05}
                value={tts.speed ?? 1.3}
                onChange={(e) => updTts("speed", parseFloat(e.target.value))}
                className="w-full"
              />
              <div className="flex items-center gap-2">
                <Input
                  type="number"
                  min={0.1}
                  max={3.0}
                  step={0.1}
                  value={tts.speed ?? ""}
                  placeholder="bo'sh = global"
                  onChange={(e) => {
                    const v = e.target.value;
                    updTts("speed", v === "" ? undefined : parseFloat(v));
                  }}
                  className="w-32"
                />
                {tts.speed != null && (
                  <Button variant="ghost" size="sm" onClick={() => updTts("speed", undefined)}>
                    Reset (global)
                  </Button>
                )}
                <span className="text-xs text-muted-foreground">
                  Tavsiya: 1.0 normal, 1.3 tezroq (default), 1.5+ juda tez
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
