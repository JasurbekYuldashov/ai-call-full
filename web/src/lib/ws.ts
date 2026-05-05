/**
 * WebSocket helper — call event'larni tinglaydi.
 * Auto-reconnect (exponential backoff), heartbeat ping/pong.
 */
import { useEffect } from "react";

import { useAuthStore } from "@/stores/auth";

const WS_BASE = import.meta.env.VITE_WS_URL ?? "ws://localhost:8000/ws";

export type CallEvent = {
  type: string;
  call_id?: number;
  [k: string]: unknown;
};

type Handler = (ev: CallEvent) => void;

class WSClient {
  private ws: WebSocket | null = null;
  private retry = 0;
  private handlers = new Set<Handler>();
  private heartbeat: number | null = null;

  connect() {
    const token = useAuthStore.getState().accessToken;
    if (!token) return;
    if (this.ws?.readyState === WebSocket.OPEN) return;

    const url = `${WS_BASE}/calls?token=${encodeURIComponent(token)}`;
    this.ws = new WebSocket(url);
    this.ws.onopen = () => {
      this.retry = 0;
      this.heartbeat = window.setInterval(() => this.ws?.send("ping"), 25_000);
    };
    this.ws.onmessage = (e) => {
      if (e.data === "pong") return;
      try {
        const ev = JSON.parse(e.data) as CallEvent;
        this.handlers.forEach((h) => h(ev));
      } catch {
        /* ignore */
      }
    };
    this.ws.onclose = () => {
      this.cleanup();
      const delay = Math.min(30_000, 1000 * 2 ** this.retry++);
      setTimeout(() => this.connect(), delay);
    };
    this.ws.onerror = () => this.ws?.close();
  }

  on(h: Handler) {
    this.handlers.add(h);
    return () => this.handlers.delete(h);
  }

  cleanup() {
    if (this.heartbeat !== null) clearInterval(this.heartbeat);
    this.heartbeat = null;
    this.ws = null;
  }

  close() {
    this.ws?.close();
    this.cleanup();
  }
}

export const wsClient = new WSClient();

/** React hook — komponentda eventlar tinglash. */
export function useCallEvents(handler: Handler) {
  useEffect(() => {
    wsClient.connect();
    return wsClient.on(handler);
  }, [handler]);
}
