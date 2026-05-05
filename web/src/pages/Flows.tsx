/**
 * Flow editor — vizual canvas (React Flow) + custom nodes + edges + side panel.
 *
 * Funksiyalar:
 *   - Drag-drop palitra (HTML5 DnD) + click qo'shish
 *   - Auto-layout (vertical tree)
 *   - Undo/Redo (history stack 50)
 *   - Multi-select + delete (Backspace/Delete/toolbar)
 *   - Duplicate (Cmd/Ctrl+D)
 *   - Save indicator (dirty flag) + beforeunload guard
 *   - Validation badge (errors/warnings live)
 *   - Custom edge: label + delete tugma hover'da
 *   - Keyboard: ⌘+S save, ⌘+Z undo, ⌘+⇧Z redo, Del delete, ⌘+D duplicate
 */
import {
  Background,
  type Connection,
  Controls,
  type Edge,
  MiniMap,
  type Node,
  type NodeChange,
  Panel,
  ReactFlow,
  ReactFlowProvider,
  addEdge,
  useEdgesState,
  useNodesState,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Copy,
  LayoutGrid,
  Plus,
  Redo2,
  Save,
  Trash2,
  Undo2,
} from "lucide-react";
import {
  type DragEvent,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { CustomEdge } from "@/features/flows/CustomEdge";
import { CustomNode } from "@/features/flows/CustomNode";
import { NodeEditor } from "@/features/flows/NodeEditor";
import { NODE_META, type NodeData, type NodeKind } from "@/features/flows/types";
import { type FlowIssue, validateFlow } from "@/features/flows/validate";
import api from "@/lib/api";
import { cn } from "@/lib/utils";

type Flow = {
  id: number;
  name: string;
  description: string | null;
  nodes: Node<NodeData>[];
  edges: Edge[];
  variables: Record<string, unknown>;
  version: number;
};

const nodeTypes = { custom: CustomNode };
const edgeTypes = { custom: CustomEdge };

// ─── Auto-layout: vertical tree (BFS) ────────────────────────────
function autoLayout(nodes: Node<NodeData>[], edges: Edge[]): Node<NodeData>[] {
  if (nodes.length === 0) return nodes;
  const adj = new Map<string, string[]>();
  edges.forEach((e) => {
    const arr = adj.get(e.source) ?? [];
    arr.push(e.target);
    adj.set(e.source, arr);
  });
  const incoming = new Map<string, number>();
  edges.forEach((e) => incoming.set(e.target, (incoming.get(e.target) ?? 0) + 1));
  const roots = nodes.filter((n) => (incoming.get(n.id) ?? 0) === 0);
  const start = roots.length > 0 ? roots : [nodes[0]];

  const level = new Map<string, number>();
  const queue: string[] = start.map((n) => n.id);
  start.forEach((n) => level.set(n.id, 0));
  while (queue.length) {
    const id = queue.shift()!;
    const lvl = level.get(id) ?? 0;
    for (const next of adj.get(id) ?? []) {
      if (!level.has(next)) {
        level.set(next, lvl + 1);
        queue.push(next);
      }
    }
  }
  let maxLvl = 0;
  level.forEach((l) => (maxLvl = Math.max(maxLvl, l)));
  nodes.forEach((n) => {
    if (!level.has(n.id)) level.set(n.id, maxLvl + 1);
  });

  const byLevel = new Map<number, string[]>();
  level.forEach((l, id) => {
    const arr = byLevel.get(l) ?? [];
    arr.push(id);
    byLevel.set(l, arr);
  });

  const HSPACE = 240;
  const VSPACE = 130;
  const positioned = new Map<string, { x: number; y: number }>();
  byLevel.forEach((ids, lvl) => {
    const total = ids.length;
    ids.forEach((id, i) => {
      positioned.set(id, {
        x: (i - (total - 1) / 2) * HSPACE,
        y: lvl * VSPACE,
      });
    });
  });

  return nodes.map((n) => ({
    ...n,
    position: positioned.get(n.id) ?? n.position,
  }));
}

type HistoryEntry = { nodes: Node<NodeData>[]; edges: Edge[] };
const HISTORY_LIMIT = 50;

function FlowEditorInner({ flow }: { flow: Flow }) {
  const qc = useQueryClient();
  const rf = useReactFlow();
  const wrapperRef = useRef<HTMLDivElement>(null);

  const [name, setName] = useState(flow.name);
  const [nodes, setNodes, onNodesChange] = useNodesState<Node<NodeData>>(flow.nodes ?? []);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(flow.edges ?? []);
  const [selectedNodeIds, setSelectedNodeIds] = useState<string[]>([]);

  const [dirty, setDirty] = useState(false);
  const [history, setHistory] = useState<HistoryEntry[]>([
    { nodes: flow.nodes ?? [], edges: flow.edges ?? [] },
  ]);
  const [historyIdx, setHistoryIdx] = useState(0);
  const skipHistory = useRef(false);

  // History push (debounced)
  useEffect(() => {
    if (skipHistory.current) {
      skipHistory.current = false;
      return;
    }
    const timer = window.setTimeout(() => {
      setHistory((h) => {
        const next = [...h.slice(0, historyIdx + 1), { nodes, edges }];
        return next.slice(-HISTORY_LIMIT);
      });
      setHistoryIdx((i) => Math.min(i + 1, HISTORY_LIMIT - 1));
      setDirty(true);
    }, 250);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges]);

  const undo = useCallback(() => {
    if (historyIdx === 0) return;
    const h = history[historyIdx - 1];
    skipHistory.current = true;
    setNodes(h.nodes);
    skipHistory.current = true;
    setEdges(h.edges);
    setHistoryIdx(historyIdx - 1);
  }, [history, historyIdx, setNodes, setEdges]);

  const redo = useCallback(() => {
    if (historyIdx >= history.length - 1) return;
    const h = history[historyIdx + 1];
    skipHistory.current = true;
    setNodes(h.nodes);
    skipHistory.current = true;
    setEdges(h.edges);
    setHistoryIdx(historyIdx + 1);
  }, [history, historyIdx, setNodes, setEdges]);

  const onConnect = useCallback(
    (c: Connection) =>
      setEdges((es) =>
        addEdge({ ...c, type: "custom", animated: false }, es),
      ),
    [setEdges],
  );

  const onDragOver = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (e: DragEvent) => {
      e.preventDefault();
      const kind = e.dataTransfer.getData("application/flow-node") as NodeKind;
      if (!kind || !NODE_META[kind]) return;

      const bounds = wrapperRef.current?.getBoundingClientRect();
      if (!bounds) return;
      const position = rf.screenToFlowPosition({
        x: e.clientX - bounds.left,
        y: e.clientY - bounds.top,
      });

      const meta = NODE_META[kind];
      const id = `${kind}_${Date.now()}_${Math.floor(Math.random() * 1000)}`;
      setNodes((ns) => [
        ...ns,
        {
          id,
          type: "custom",
          position,
          data: { kind, label: meta.label, config: {} },
        } as Node<NodeData>,
      ]);
    },
    [rf, setNodes],
  );

  const updateNodeData = useCallback(
    (id: string, data: NodeData) => {
      setNodes((ns) => ns.map((n) => (n.id === id ? { ...n, data } : n)));
    },
    [setNodes],
  );

  const deleteSelected = useCallback(() => {
    if (selectedNodeIds.length === 0) {
      const selectedEdges = edges.filter((e) => e.selected);
      if (selectedEdges.length > 0) {
        setEdges((es) => es.filter((e) => !e.selected));
      }
      return;
    }
    const ids = new Set(selectedNodeIds);
    setNodes((ns) => ns.filter((n) => !ids.has(n.id)));
    setEdges((es) => es.filter((e) => !ids.has(e.source) && !ids.has(e.target)));
    setSelectedNodeIds([]);
  }, [selectedNodeIds, edges, setNodes, setEdges]);

  const duplicateSelected = useCallback(() => {
    if (selectedNodeIds.length === 0) return;
    const orig = nodes.filter((n) => selectedNodeIds.includes(n.id));
    const copies: Node<NodeData>[] = orig.map((n) => ({
      ...n,
      id: `${n.data.kind}_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
      position: { x: n.position.x + 40, y: n.position.y + 40 },
      selected: false,
    }));
    setNodes((ns) => [...ns, ...copies]);
  }, [selectedNodeIds, nodes, setNodes]);

  const onAutoLayout = useCallback(() => {
    setNodes((ns) => autoLayout(ns, edges));
    setTimeout(() => rf.fitView({ duration: 300, padding: 0.2 }), 50);
  }, [edges, setNodes, rf]);

  const save = useMutation({
    mutationFn: async () =>
      (await api.patch<Flow>(`/flows/${flow.id}`, { name, nodes, edges })).data,
    onSuccess: () => {
      setDirty(false);
      toast.success("Saqlandi");
      qc.invalidateQueries({ queryKey: ["flows"] });
    },
    onError: () => toast.error("Saqlash xato"),
  });

  // Keyboard shortcuts
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const meta = e.metaKey || e.ctrlKey;
      const tag = (e.target as HTMLElement)?.tagName;
      const inInput = ["INPUT", "TEXTAREA", "SELECT"].includes(tag);

      if (meta && e.key === "s") {
        e.preventDefault();
        save.mutate();
      } else if (meta && e.key === "z" && !e.shiftKey) {
        e.preventDefault();
        undo();
      } else if (meta && (e.key === "Z" || (e.key === "z" && e.shiftKey))) {
        e.preventDefault();
        redo();
      } else if (meta && e.key === "d") {
        e.preventDefault();
        duplicateSelected();
      } else if (!inInput && (e.key === "Delete" || e.key === "Backspace")) {
        e.preventDefault();
        deleteSelected();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [save, undo, redo, duplicateSelected, deleteSelected]);

  const onNodesChangeWrapped = useCallback(
    (changes: NodeChange<Node<NodeData>>[]) => {
      onNodesChange(changes);
      setTimeout(() => {
        setSelectedNodeIds(rf.getNodes().filter((n) => n.selected).map((n) => n.id));
      }, 0);
    },
    [onNodesChange, rf],
  );

  const issues: FlowIssue[] = useMemo(() => validateFlow(nodes, edges), [nodes, edges]);
  const errors = issues.filter((i) => i.level === "error");
  const warnings = issues.filter((i) => i.level === "warning");

  const selected = nodes.find(
    (n) => n.id === selectedNodeIds[0] && selectedNodeIds.length === 1,
  );

  // beforeunload — saqlanmagan o'zgarishlar
  useEffect(() => {
    if (!dirty) return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  return (
    <div className="flex h-[calc(100vh-7rem)] flex-col gap-3">
      <div className="flex items-center gap-2">
        <Input
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            setDirty(true);
          }}
          className="max-w-xs"
        />
        <div className="flex items-center gap-1">
          <Button size="icon" variant="ghost" disabled={historyIdx === 0} onClick={undo} title="Undo (⌘Z)">
            <Undo2 className="h-4 w-4" />
          </Button>
          <Button size="icon" variant="ghost" disabled={historyIdx >= history.length - 1} onClick={redo} title="Redo (⌘⇧Z)">
            <Redo2 className="h-4 w-4" />
          </Button>
          <Button size="icon" variant="ghost" disabled={selectedNodeIds.length === 0} onClick={duplicateSelected} title="Duplicate (⌘D)">
            <Copy className="h-4 w-4" />
          </Button>
          <Button size="icon" variant="ghost" disabled={selectedNodeIds.length === 0} onClick={deleteSelected} title="Delete (Del)">
            <Trash2 className="h-4 w-4" />
          </Button>
          <Button size="icon" variant="ghost" onClick={onAutoLayout} title="Auto-layout">
            <LayoutGrid className="h-4 w-4" />
          </Button>
        </div>

        <div className="ml-auto flex items-center gap-2">
          {errors.length > 0 ? (
            <Badge variant="destructive" title={errors.map((i) => i.message).join("\n")}>
              <AlertCircle className="mr-1 h-3 w-3" />
              {errors.length} xato
            </Badge>
          ) : warnings.length > 0 ? (
            <Badge variant="warning" title={warnings.map((i) => i.message).join("\n")}>
              <AlertTriangle className="mr-1 h-3 w-3" />
              {warnings.length} ogoh
            </Badge>
          ) : (
            <Badge variant="success" title="Flow to'g'ri">
              <CheckCircle2 className="mr-1 h-3 w-3" />
              OK
            </Badge>
          )}
          {dirty && <span className="text-xs text-amber-500">● saqlanmagan</span>}
          <Button onClick={() => save.mutate()} disabled={save.isPending}>
            <Save className="mr-1 h-4 w-4" />
            {save.isPending ? "Saqlanmoqda…" : "Saqlash"}
          </Button>
        </div>
      </div>

      <div className="flex flex-1 gap-3" ref={wrapperRef}>
        <Card className="w-48 shrink-0">
          <CardContent className="space-y-1.5 p-2">
            <div className="mb-2 px-1 text-xs font-semibold text-muted-foreground">SUDRANG ↓</div>
            {(Object.keys(NODE_META) as NodeKind[]).map((k) => (
              <div
                key={k}
                draggable
                onDragStart={(e) => {
                  e.dataTransfer.setData("application/flow-node", k);
                  e.dataTransfer.effectAllowed = "move";
                }}
                onClick={() => {
                  const meta = NODE_META[k];
                  const id = `${k}_${Date.now()}_${Math.floor(Math.random() * 1000)}`;
                  const pos = rf.screenToFlowPosition({
                    x: window.innerWidth / 2,
                    y: window.innerHeight / 2,
                  });
                  setNodes((ns) => [
                    ...ns,
                    { id, type: "custom", position: pos, data: { kind: k, label: meta.label, config: {} } } as Node<NodeData>,
                  ]);
                }}
                className={cn(
                  "flex w-full cursor-grab items-center gap-2 rounded-md border px-2 py-1.5 text-left text-sm hover:opacity-80 active:cursor-grabbing",
                  NODE_META[k].color,
                )}
              >
                <Plus className="h-3 w-3" />
                <span className="text-base">{NODE_META[k].emoji}</span>
                <span>{NODE_META[k].label}</span>
              </div>
            ))}
            <div className="mt-3 border-t pt-2 px-1 text-[10px] leading-relaxed text-muted-foreground">
              <div>⌘/Ctrl + S — saqlash</div>
              <div>⌘/Ctrl + Z — undo</div>
              <div>⌘/Ctrl + ⇧Z — redo</div>
              <div>⌘/Ctrl + D — duplicate</div>
              <div>Del — o'chirish</div>
            </div>
          </CardContent>
        </Card>

        <div
          className="flex-1 rounded-lg border bg-background"
          onDrop={onDrop}
          onDragOver={onDragOver}
        >
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            edgeTypes={edgeTypes}
            defaultEdgeOptions={{ type: "custom" }}
            onNodesChange={onNodesChangeWrapped}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onPaneClick={() => setSelectedNodeIds([])}
            multiSelectionKeyCode={["Meta", "Control", "Shift"]}
            deleteKeyCode={null}
            fitView
          >
            <Background />
            <MiniMap pannable zoomable />
            <Controls />
            <Panel position="top-right" className="text-xs text-muted-foreground">
              v{flow.version} · {nodes.length} node · {edges.length} edge
            </Panel>
          </ReactFlow>
        </div>

        {selected && (
          <NodeEditor
            node={selected}
            onChange={(data) => updateNodeData(selected.id, data)}
          />
        )}
      </div>
    </div>
  );
}

export function FlowsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["flows"],
    queryFn: async () => (await api.get<Flow[]>("/flows")).data,
  });

  const create = useMutation({
    mutationFn: async () =>
      (await api.post<Flow>("/flows", {
        name: "Yangi flow",
        nodes: [
          {
            id: "start_1",
            type: "custom",
            position: { x: 0, y: 0 },
            data: { kind: "start", label: "Start", config: {} },
          },
        ],
        edges: [],
      })).data,
    onSuccess: () => {
      toast.success("Flow yaratildi");
      qc.invalidateQueries({ queryKey: ["flows"] });
    },
  });

  const [activeId, setActiveId] = useState<number | null>(null);

  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/flows/${id}`),
    onSuccess: () => {
      toast.success("O'chirildi");
      qc.invalidateQueries({ queryKey: ["flows"] });
      setActiveId(null);
    },
  });

  useEffect(() => {
    if (!activeId && data && data.length > 0) setActiveId(data[0].id);
  }, [data, activeId]);

  const active = data?.find((f) => f.id === activeId);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Flow editor</h1>
        <Button onClick={() => create.mutate()}>
          <Plus className="mr-1 h-4 w-4" /> Yangi flow
        </Button>
      </div>

      {isLoading && <div className="text-sm text-muted-foreground">Yuklanmoqda…</div>}

      {data && data.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {data.map((f) => (
            <div key={f.id} className="flex items-center gap-1">
              <Button
                size="sm"
                variant={activeId === f.id ? "default" : "outline"}
                onClick={() => setActiveId(f.id)}
              >
                {f.name}
              </Button>
              {activeId === f.id && (
                <Button
                  size="icon"
                  variant="ghost"
                  className="h-7 w-7"
                  onClick={() => {
                    if (confirm(`"${f.name}" flowni o'chirasizmi?`)) del.mutate(f.id);
                  }}
                  title="Flowni o'chirish"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              )}
            </div>
          ))}
        </div>
      )}

      {active && (
        <ReactFlowProvider>
          <FlowEditorInner key={active.id} flow={active} />
        </ReactFlowProvider>
      )}
    </div>
  );
}
