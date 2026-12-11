import {act, cleanup, renderHook} from '@testing-library/react';
import {QueryClient, QueryClientProvider} from '@tanstack/react-query';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';
import type {ReactNode} from 'react';
import {useChannelLive} from '../src/useChannelLive';

// Replace only the transport: real hook/cache state tests recovery without sleeps.
class Socket {
  static OPEN = 1;
  static CONNECTING = 0;
  static all: Socket[] = [];
  readyState = 0;
  onopen: (() => void) | null = null;
  onmessage: ((event: {data: string}) => void) | null = null;
  onclose: ((event: {code: number}) => void) | null = null;
  send = vi.fn();
  close = vi.fn((code = 1000) => {
    this.readyState = 3;
    this.onclose?.({code});
  });
  constructor(public url: URL) { Socket.all.push(this); }
  open() { this.readyState = 1; this.onopen?.(); }
  state(revision: number) {
    this.onmessage?.({data: JSON.stringify({type:'state',online:['Alice'],typing:[],revision})});
  }
}
let client: QueryClient;
beforeEach(() => {
  vi.useFakeTimers(); Socket.all = [];
  vi.stubGlobal('WebSocket', Socket);
  client = new QueryClient({defaultOptions:{queries:{retry:false}}});
});
afterEach(() => { cleanup(); client.clear(); vi.useRealTimers(); vi.unstubAllGlobals(); });
function setup() {
  return renderHook(() => useChannelLive('workspace','channel','private-token'), {
    wrapper: ({children}: {children: ReactNode}) => <QueryClientProvider client={client}>{children}</QueryClientProvider>,
  });
}

test('reconnect reauthenticates, clears stale presence and resyncs even at the same revision', () => {
  const invalidation = vi.spyOn(client,'invalidateQueries');
  const hook = setup(); const first = Socket.all[0];
  expect(first.url.search).toBe(''); // bearer stays out of URLs and proxy logs
  act(() => { first.open(); first.state(7); });
  expect(first.send).toHaveBeenCalledWith(JSON.stringify({token:'private-token'}));
  expect(hook.result.current.online).toEqual(['Alice']);
  expect(invalidation).toHaveBeenCalledTimes(1);
  act(() => first.state(7));
  expect(invalidation).toHaveBeenCalledTimes(1);
  act(() => first.close(1006));
  expect(hook.result.current.status).toBe('Reconnecting');
  expect(hook.result.current.online).toEqual([]);
  act(() => vi.advanceTimersByTime(1000));
  const second = Socket.all[1];
  act(() => { second.open(); second.state(7); });
  expect(invalidation).toHaveBeenCalledTimes(2);
  expect(second.send).toHaveBeenCalledWith(JSON.stringify({token:'private-token'}));
  act(() => vi.advanceTimersByTime(15000));
  expect(second.send).toHaveBeenCalledWith('{"type":"heartbeat"}');
  hook.unmount();
  expect(second.close).toHaveBeenCalled();
  act(() => vi.advanceTimersByTime(60000));
  expect(Socket.all).toHaveLength(2);
});

test('repeated transport failures back off to 30 seconds and unmount cancels pending retry', () => {
  const hook = setup();
  for (const delay of [1000,2000,4000,8000,16000,30000,30000]) {
    const count = Socket.all.length;
    act(() => Socket.all[count-1].close(1006));
    act(() => vi.advanceTimersByTime(delay-1));
    expect(Socket.all).toHaveLength(count);
    act(() => vi.advanceTimersByTime(1));
    expect(Socket.all).toHaveLength(count+1);
  }
  act(() => Socket.all.at(-1)!.close(1006));
  hook.unmount();
  act(() => vi.advanceTimersByTime(60000));
  expect(Socket.all).toHaveLength(8);
});

test('policy denial stops retries and malformed frames cannot retain connected presence', () => {
  const hook = setup(); const first = Socket.all[0];
  act(() => {first.open(); first.state(1); first.onmessage?.({data:'{invalid'});});
  expect(first.close).toHaveBeenCalledWith(1002,'Invalid live state');
  expect(hook.result.current.online).toEqual([]);
  act(() => vi.advanceTimersByTime(1000));
  const second = Socket.all[1];
  act(() => {second.open(); second.close(1008);});
  expect(hook.result.current.status).toBe('Session expired or access revoked');
  act(() => vi.advanceTimersByTime(60000));
  expect(Socket.all).toHaveLength(2);
});


test('bounded state accepts the server maximum of escaped Unicode presence names', () => {
  const hook = setup(); const socket = Socket.all[0];
  const name = 'λ'.repeat(100);
  const data = JSON.stringify({type:'state', revision:1, online:Array(100).fill(name), typing:Array(100).fill(name)})
    .replaceAll('λ', '\\u03bb');
  expect(data.length).toBeGreaterThan(20000);
  act(() => {socket.open(); socket.onmessage?.({data});});
  expect(hook.result.current.status).toBe('Connected');
  expect(hook.result.current.online).toHaveLength(100);
});
