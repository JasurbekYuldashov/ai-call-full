import { Handle, type NodeProps, Position } from "@xyflow/react";

import { cn } from "@/lib/utils";

import { NODE_META, type NodeData, type NodeKind } from "./types";

export function CustomNode({ data, selected }: NodeProps & { data: NodeData }) {
  const meta = NODE_META[data.kind as NodeKind] ?? NODE_META.say;
  const isStart = data.kind === "start";
  const isEnd = data.kind === "end";

  return (
    <div
      className={cn(
        "min-w-[170px] rounded-lg border-2 p-3 shadow-sm transition",
        meta.color,
        selected ? "border-primary ring-2 ring-primary/40" : "border-border",
      )}
    >
      {!isStart && <Handle type="target" position={Position.Top} />}
      <div className="flex items-center gap-2 text-sm font-semibold">
        <span className="text-base">{meta.emoji}</span>
        <span>{data.label || meta.label}</span>
      </div>
      <div className="mt-1 text-[10px] uppercase tracking-wide text-muted-foreground">
        {data.kind}
      </div>
      {!isEnd && <Handle type="source" position={Position.Bottom} />}
    </div>
  );
}
