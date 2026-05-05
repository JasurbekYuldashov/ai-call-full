/**
 * Jonli qo'ng'iroqlar dashboard'i — WebSocket'dan event'larni oladi va ko'rsatadi.
 */
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { type CallEvent, useCallEvents } from "@/lib/ws";

type LiveCall = {
  call_id: number;
  status: string;
  phone?: string;
  agent_id?: number;
  transcript: { role: "user" | "bot"; text: string; ts: string }[];
};

export function LivePage() {
  const [calls, setCalls] = useState<Record<number, LiveCall>>({});

  useCallEvents((ev: CallEvent) => {
    const id = ev.call_id;
    if (!id) return;

    setCalls((prev) => {
      const cur: LiveCall = prev[id] ?? { call_id: id, status: "?", transcript: [] };
      const next: LiveCall = { ...cur };

      if (ev.type === "call.queued" || ev.type === "call.dialing" || ev.type === "call.answered") {
        next.status = ev.type.split(".")[1];
        if (ev.phone) next.phone = String(ev.phone);
        if (ev.agent_id) next.agent_id = Number(ev.agent_id);
      } else if (ev.type === "call.transcript") {
        next.transcript = [
          ...cur.transcript,
          {
            role: (ev.role as "user" | "bot") ?? "bot",
            text: String(ev.text ?? ""),
            ts: new Date().toISOString(),
          },
        ];
      } else if (ev.type === "call.ended") {
        next.status = String(ev.status ?? "ended");
      }

      return { ...prev, [id]: next };
    });
  });

  const list = Object.values(calls).reverse();

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Jonli qo'ng'iroqlar</h1>
      {list.length === 0 && (
        <p className="text-sm text-muted-foreground">
          Jonli qo'ng'iroqlar yo'q. Yangi qo'ng'iroq boshlanganda shu yerda ko'rinadi.
        </p>
      )}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {list.map((c) => (
          <Card key={c.call_id}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0">
              <CardTitle className="text-base">
                #{c.call_id} — {c.phone ?? "—"}
              </CardTitle>
              <Badge>{c.status}</Badge>
            </CardHeader>
            <CardContent>
              <div className="max-h-72 space-y-2 overflow-auto">
                {c.transcript.map((t, i) => (
                  <div
                    key={i}
                    className={`flex ${t.role === "bot" ? "justify-start" : "justify-end"}`}
                  >
                    <div
                      className={`max-w-[80%] rounded-lg px-3 py-1.5 text-sm ${
                        t.role === "bot"
                          ? "bg-muted text-foreground"
                          : "bg-primary text-primary-foreground"
                      }`}
                    >
                      {t.text}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
