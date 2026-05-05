/** Flow node turlari va meta. */

export type NodeKind =
  | "start"
  | "say"
  | "ask"
  | "llm"
  | "branch"
  | "http"
  | "set_var"
  | "webhook"
  | "transfer"
  | "end";

export type NodeMeta = {
  kind: NodeKind;
  label: string;
  emoji: string;
  color: string;          // tailwind bg
  description: string;
};

export const NODE_META: Record<NodeKind, NodeMeta> = {
  start: { kind: "start", label: "Start", emoji: "▶", color: "bg-emerald-100 dark:bg-emerald-900/30", description: "Suhbat boshlanish nuqtasi" },
  say: { kind: "say", label: "Say", emoji: "💬", color: "bg-blue-100 dark:bg-blue-900/30", description: "Bot belgilangan matnni aytadi" },
  ask: { kind: "ask", label: "Ask", emoji: "❓", color: "bg-amber-100 dark:bg-amber-900/30", description: "Savol berib, user javobini kutadi" },
  llm: { kind: "llm", label: "LLM auto", emoji: "🤖", color: "bg-purple-100 dark:bg-purple-900/30", description: "Gemini suhbatni davom ettiradi" },
  branch: { kind: "branch", label: "Branch", emoji: "🔀", color: "bg-pink-100 dark:bg-pink-900/30", description: "O'zgaruvchi qiymatiga qarab bo'linish" },
  http: { kind: "http", label: "HTTP API", emoji: "🌐", color: "bg-cyan-100 dark:bg-cyan-900/30", description: "Tashqi REST chaqiriq" },
  set_var: { kind: "set_var", label: "Set var", emoji: "📝", color: "bg-slate-100 dark:bg-slate-800", description: "O'zgaruvchini o'rnatish" },
  webhook: { kind: "webhook", label: "Webhook", emoji: "📤", color: "bg-yellow-100 dark:bg-yellow-900/30", description: "Tashqi tizimga voqea yuborish" },
  transfer: { kind: "transfer", label: "Transfer", emoji: "📞", color: "bg-orange-100 dark:bg-orange-900/30", description: "Operatorga uzatish" },
  end: { kind: "end", label: "End", emoji: "⏹", color: "bg-red-100 dark:bg-red-900/30", description: "Suhbatni yakunlash" },
};

export type NodeData = {
  kind: NodeKind;
  label: string;
  config: Record<string, unknown>;     // node turiga xos sozlamalar
};
