/**
 * Tanlangan node uchun side panel — node turiga qarab forma ko'rsatadi.
 */
import type { Node } from "@xyflow/react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

import { NODE_META, type NodeData, type NodeKind } from "./types";

type Props = {
  node: Node<NodeData>;
  onChange: (data: NodeData) => void;
};

export function NodeEditor({ node, onChange }: Props) {
  const data = node.data;
  const meta = NODE_META[data.kind as NodeKind];
  const cfg = data.config ?? {};

  const setLabel = (v: string) => onChange({ ...data, label: v });
  const setCfg = (k: string, v: unknown) =>
    onChange({ ...data, config: { ...cfg, [k]: v } });

  return (
    <Card className="w-80 shrink-0">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <span className="text-xl">{meta.emoji}</span>
          {meta.label}
        </CardTitle>
        <p className="text-xs text-muted-foreground">{meta.description}</p>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-1.5">
          <Label className="text-xs">Yorliq</Label>
          <Input value={data.label} onChange={(e) => setLabel(e.target.value)} />
        </div>

        {data.kind === "say" && (
          <div className="space-y-1.5">
            <Label className="text-xs">Bot matn</Label>
            <Textarea
              rows={4}
              value={(cfg.text as string) ?? ""}
              onChange={(e) => setCfg("text", e.target.value)}
              placeholder="Assalomu alaykum..."
            />
          </div>
        )}

        {data.kind === "ask" && (
          <>
            <div className="space-y-1.5">
              <Label className="text-xs">Savol</Label>
              <Textarea
                rows={3}
                value={(cfg.question as string) ?? ""}
                onChange={(e) => setCfg("question", e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Javob saqlanadigan o'zgaruvchi</Label>
              <Input
                value={(cfg.var_name as string) ?? ""}
                onChange={(e) => setCfg("var_name", e.target.value)}
                placeholder="user_answer"
              />
            </div>
          </>
        )}

        {data.kind === "llm" && (
          <div className="space-y-1.5">
            <Label className="text-xs">Qo'shimcha system instruction</Label>
            <Textarea
              rows={4}
              value={(cfg.instruction as string) ?? ""}
              onChange={(e) => setCfg("instruction", e.target.value)}
              placeholder="Optional — agent system_prompt ustiga"
            />
          </div>
        )}

        {data.kind === "branch" && (
          <>
            <div className="space-y-1.5">
              <Label className="text-xs">Tekshiriladigan o'zgaruvchi</Label>
              <Input
                value={(cfg.var_name as string) ?? ""}
                onChange={(e) => setCfg("var_name", e.target.value)}
                placeholder="user_intent"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Filiallar (JSON)</Label>
              <Textarea
                rows={5}
                className="font-mono text-xs"
                value={JSON.stringify(cfg.cases ?? {}, null, 2)}
                onChange={(e) => {
                  try {
                    setCfg("cases", JSON.parse(e.target.value));
                  } catch {
                    /* noop while typing */
                  }
                }}
              />
            </div>
          </>
        )}

        {data.kind === "http" && (
          <>
            <div className="space-y-1.5">
              <Label className="text-xs">Method</Label>
              <Input
                value={(cfg.method as string) ?? "GET"}
                onChange={(e) => setCfg("method", e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">URL</Label>
              <Input
                value={(cfg.url as string) ?? ""}
                onChange={(e) => setCfg("url", e.target.value)}
                placeholder="https://api.example.com/..."
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Body (JSON template)</Label>
              <Textarea
                rows={4}
                className="font-mono text-xs"
                value={(cfg.body as string) ?? ""}
                onChange={(e) => setCfg("body", e.target.value)}
                placeholder='{"phone": "{{contact.phone}}"}'
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Natija saqlanadigan var</Label>
              <Input
                value={(cfg.result_var as string) ?? ""}
                onChange={(e) => setCfg("result_var", e.target.value)}
                placeholder="api_result"
              />
            </div>
          </>
        )}

        {data.kind === "set_var" && (
          <>
            <div className="space-y-1.5">
              <Label className="text-xs">O'zgaruvchi nomi</Label>
              <Input
                value={(cfg.var_name as string) ?? ""}
                onChange={(e) => setCfg("var_name", e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Qiymat (yoki ifoda)</Label>
              <Input
                value={(cfg.value as string) ?? ""}
                onChange={(e) => setCfg("value", e.target.value)}
                placeholder='masalan: "active" yoki {{user_answer}}'
              />
            </div>
          </>
        )}

        {data.kind === "webhook" && (
          <div className="space-y-1.5">
            <Label className="text-xs">Webhook event nomi</Label>
            <Input
              value={(cfg.event as string) ?? ""}
              onChange={(e) => setCfg("event", e.target.value)}
              placeholder="custom.user_completed"
            />
          </div>
        )}

        {data.kind === "transfer" && (
          <div className="space-y-1.5">
            <Label className="text-xs">Operator telefoni</Label>
            <Input
              value={(cfg.target_phone as string) ?? ""}
              onChange={(e) => setCfg("target_phone", e.target.value)}
              placeholder="998901234567"
            />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
