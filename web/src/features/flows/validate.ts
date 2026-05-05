/**
 * Flow validatsiya: start node bormi, ulanmagan node'lar, cycle, duplicate IDs.
 * Live error/warning ro'yxatini qaytaradi.
 */
import type { Edge, Node } from "@xyflow/react";

import type { NodeData } from "./types";

export type FlowIssue = {
  level: "error" | "warning";
  message: string;
  nodeId?: string;
};

export function validateFlow(nodes: Node<NodeData>[], edges: Edge[]): FlowIssue[] {
  const issues: FlowIssue[] = [];
  if (nodes.length === 0) {
    issues.push({ level: "error", message: "Flow bo'sh — kamida 1 node qo'shing" });
    return issues;
  }

  const starts = nodes.filter((n) => n.data.kind === "start");
  if (starts.length === 0) {
    issues.push({ level: "error", message: "Start node yo'q" });
  } else if (starts.length > 1) {
    issues.push({ level: "error", message: `Start node ${starts.length} ta — faqat 1 ta bo'lishi kerak` });
  }

  const ends = nodes.filter((n) => n.data.kind === "end");
  if (ends.length === 0) {
    issues.push({ level: "warning", message: "End node yo'q — flow qachon tugashini belgilang" });
  }

  // Duplicate IDs
  const ids = new Set<string>();
  nodes.forEach((n) => {
    if (ids.has(n.id)) {
      issues.push({ level: "error", message: `Dublikat node ID: ${n.id}`, nodeId: n.id });
    }
    ids.add(n.id);
  });

  // Ulanmagan node'lar (start dan tashqari kirish handle yo'q)
  const incoming = new Map<string, number>();
  const outgoing = new Map<string, number>();
  edges.forEach((e) => {
    incoming.set(e.target, (incoming.get(e.target) ?? 0) + 1);
    outgoing.set(e.source, (outgoing.get(e.source) ?? 0) + 1);
  });
  nodes.forEach((n) => {
    if (n.data.kind !== "start" && (incoming.get(n.id) ?? 0) === 0) {
      issues.push({
        level: "warning",
        message: `Node "${n.data.label}" hech qayerga ulanmagan (incoming yo'q)`,
        nodeId: n.id,
      });
    }
    if (n.data.kind !== "end" && (outgoing.get(n.id) ?? 0) === 0) {
      issues.push({
        level: "warning",
        message: `Node "${n.data.label}" davomi yo'q (outgoing yo'q)`,
        nodeId: n.id,
      });
    }
  });

  // Cycle detection (start dan boshlab DFS)
  if (starts.length === 1) {
    const adj = new Map<string, string[]>();
    edges.forEach((e) => {
      const arr = adj.get(e.source) ?? [];
      arr.push(e.target);
      adj.set(e.source, arr);
    });
    const visiting = new Set<string>();
    const visited = new Set<string>();
    function dfs(id: string): boolean {
      if (visiting.has(id)) return true;
      if (visited.has(id)) return false;
      visiting.add(id);
      for (const next of adj.get(id) ?? []) {
        if (dfs(next)) return true;
      }
      visiting.delete(id);
      visited.add(id);
      return false;
    }
    if (dfs(starts[0].id)) {
      issues.push({ level: "warning", message: "Flowda sikl mavjud (cycle)" });
    }
  }

  return issues;
}
