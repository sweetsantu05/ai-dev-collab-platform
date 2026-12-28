import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';

type NoticeState = { type: 'notices'; revision: number; total: number; unread: number };

function readState(raw: unknown): NoticeState {
  if (typeof raw !== 'string' || raw.length > 256) throw new Error('Invalid notice frame');
  const value = JSON.parse(raw);
  if (value?.type !== 'notices' || !Number.isSafeInteger(value.revision) || value.revision < 0 ||
      !Number.isSafeInteger(value.total) || value.total < 0 ||
      !Number.isSafeInteger(value.unread) || value.unread < 0 || value.unread > value.total)
    throw new Error('Invalid notice state');
  return value;
}

export function useNoticeLive(workspace: string | undefined, token: string) {
  const cache = useQueryClient();
  useEffect(() => {
    if (!workspace || typeof WebSocket === 'undefined') return;
    let stopped = false, retry = 0, timer = 0, heartbeat = 0;
    let revision = -1, total = -1, unread = -1;
    let socket: WebSocket | undefined;
    const connect = () => {
      const url = new URL(`/api/v1/workspaces/${workspace}/notifications/live`, location.href);
      url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(url);
      socket = ws;
      ws.onopen = () => {
        if (stopped) { ws.close(); return; }
        ws.send(JSON.stringify({ token }));
        heartbeat = window.setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send('{"type":"heartbeat"}');
        }, 15000);
      };
      ws.onmessage = event => {
        if (stopped) return;
        let state: NoticeState;
        try { state = readState(event.data); }
        catch { ws.close(1002, 'Invalid notice state'); return; }
        retry = 0;
        if (state.revision !== revision || state.total !== total || state.unread !== unread) {
          revision = state.revision;
          total = state.total;
          unread = state.unread;
          void cache.invalidateQueries({ queryKey: ['discussion', workspace, token, 'notices'] });
        }
      };
      ws.onclose = event => {
        clearInterval(heartbeat);
        if (stopped) return;
        if (event.code === 1008) {
          cache.removeQueries({ queryKey: ['discussion', workspace, token, 'notices'] });
          return;
        }
        revision = -1; total = -1; unread = -1;
        timer = window.setTimeout(connect, Math.min(30000, 1000 * 2 ** Math.min(retry++, 5)));
      };
    };
    connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      clearInterval(heartbeat);
      if (socket?.readyState === WebSocket.OPEN) socket.close();
      else if (socket?.readyState === WebSocket.CONNECTING) socket.onopen = () => socket?.close();
    };
  }, [cache, workspace, token]);
}
