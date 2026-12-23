import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'

type Live = {online: string[]; typing: string[]; revision: number}
function liveState(raw: unknown): Live {
  if (typeof raw !== 'string' || raw.length > 131072) throw new Error('Invalid live frame')
  const state = JSON.parse(raw)
  if (state?.type !== 'state' || !Number.isSafeInteger(state.revision) || state.revision < 0 ||
      !Array.isArray(state.online) || !Array.isArray(state.typing) ||
      state.online.length > 100 || state.typing.length > 100 ||
      ![...state.online, ...state.typing].every(name => typeof name === 'string'))
    throw new Error('Invalid live state')
  return state
}
export function useChannelLive(workspace: string, channel: string, token: string) {
  const cache = useQueryClient()
  const socket = useRef<WebSocket | null>(null)
  const lastTyped = useRef(0)
  const [status, setStatus] = useState('Connecting')
  const [state, setState] = useState<Live>({ online: [], typing: [], revision: -1 })
  useEffect(() => {
    if (!channel) return
    let stopped = false, retry = 0, timer = 0, heartbeat = 0, revision = -1
    const connect = () => {
      setStatus('Connecting')
      const url = new URL('/api/v1/workspaces/'+workspace+'/channels/'+channel+'/live',location.href)
      url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(url)
      socket.current = ws
      ws.onopen = () => {
        if (stopped) return
        ws.send(JSON.stringify({token}))
        heartbeat = window.setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send('{"type":"heartbeat"}')
        }, 15000)
      }
      ws.onmessage = event => {
        if (stopped) return
        let message: Live
        try { message = liveState(event.data) }
        catch {
          // Closing a broken protocol clears stale presence and uses bounded retry.
          ws.close(1002, 'Invalid live state'); return
        }
        setStatus('Connected'); setState(message); retry = 0
        if (message.revision !== revision) {
          revision = message.revision
          void cache.invalidateQueries({ queryKey: ['discussion',workspace,token] })
        }
      }
      ws.onclose = event => {
        clearInterval(heartbeat)
        if (stopped) return
        revision = -1
        setState({ online: [], typing: [], revision })
        if (event.code === 1008) {setStatus('Session expired or access revoked'); return}
        setStatus('Reconnecting')
        timer = window.setTimeout(connect, Math.min(30000,1000*2**Math.min(retry++,5)))
      }
    }
    connect()
    return () => {
      stopped = true; clearTimeout(timer); clearInterval(heartbeat)
      const ws = socket.current
      if (ws?.readyState === WebSocket.OPEN) ws.close()
      else if (ws?.readyState === WebSocket.CONNECTING) ws.onopen = () => ws.close()
      socket.current = null
    }
  }, [cache,workspace,channel,token])
  return { status, ...state, typingPulse() {
    if (socket.current?.readyState === WebSocket.OPEN && Date.now()-lastTyped.current>2000) {
      lastTyped.current = Date.now(); socket.current.send('{"type":"typing"}')
    }
  }}
}
