import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import api from "@/lib/api";

type AppSettings = {
  yandex_tts_voice: string;
  yandex_tts_role: string;
  yandex_tts_speed: number;
};

const VOICES = ["yulduz", "nigora", "lera", "alena", "filipp", "ermil"];
const ROLES = ["neutral", "friendly", "good", "strict", "evil"];

export function AdminSettingsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery<AppSettings>({
    queryKey: ["admin-settings"],
    queryFn: async () => (await api.get<AppSettings>("/admin/settings")).data,
  });

  const [voice, setVoice] = useState("yulduz");
  const [role, setRole] = useState("friendly");
  const [speed, setSpeed] = useState(1.3);

  useEffect(() => {
    if (data) {
      setVoice(data.yandex_tts_voice);
      setRole(data.yandex_tts_role);
      setSpeed(data.yandex_tts_speed);
    }
  }, [data]);

  const save = useMutation({
    mutationFn: async () =>
      (await api.patch<AppSettings>("/admin/settings", {
        yandex_tts_voice: voice,
        yandex_tts_role: role,
        yandex_tts_speed: Number(speed),
      })).data,
    onSuccess: (d) => {
      toast.success("Saqlandi");
      qc.setQueryData(["admin-settings"], d);
    },
    onError: (e: any) => {
      toast.error(e?.response?.data?.detail || "Xatolik");
    },
  });

  if (isLoading) return <div>Yuklanmoqda...</div>;

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Settings</h1>

      <Card>
        <CardHeader>
          <CardTitle>Yandex SpeechKit (TTS)</CardTitle>
          <p className="text-sm text-muted-foreground">
            Bu sozlamalar barcha tashkilotlar uchun global. O'zgartirish darhol kuchga kiradi (cache 15s).
          </p>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="voice">Voice</Label>
            <select
              id="voice"
              value={voice}
              onChange={(e) => setVoice(e.target.value)}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              {VOICES.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="role">Role / Emotion</Label>
            <select
              id="role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="speed">
              Speed: <span className="font-mono font-bold">{speed.toFixed(2)}x</span>
            </Label>
            <input
              id="speed"
              type="range"
              min={0.5}
              max={2.5}
              step={0.05}
              value={speed}
              onChange={(e) => setSpeed(parseFloat(e.target.value))}
              className="w-full"
            />
            <div className="flex items-center gap-2">
              <Input
                type="number"
                min={0.1}
                max={3.0}
                step={0.1}
                value={speed}
                onChange={(e) => setSpeed(parseFloat(e.target.value) || 1.0)}
                className="w-32"
              />
              <span className="text-xs text-muted-foreground">
                Tavsiya: 1.0 (normal), 1.3 (tezroq, default), 1.5+ (juda tez)
              </span>
            </div>
          </div>

          <Button onClick={() => save.mutate()} disabled={save.isPending}>
            {save.isPending ? "Saqlanmoqda..." : "Saqlash"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
