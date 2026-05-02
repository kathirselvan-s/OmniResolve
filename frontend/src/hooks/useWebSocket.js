import { useEffect, useRef, useState, useCallback } from 'react'

export function useWebSocket(onMessage) {
  const ws = useRef(null)
  const [connected, setConnected] = useState(false)
  const reconnectTimer = useRef(null)

  const connect = useCallback(() => {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${proto}://${window.location.host}/ws/dashboard`
    ws.current = new WebSocket(url)

    ws.current.onopen = () => { setConnected(true) }
    ws.current.onclose = () => {
      setConnected(false)
      reconnectTimer.current = setTimeout(connect, 3000)
    }
    ws.current.onerror = () => { ws.current.close() }
    ws.current.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.type !== 'ping') onMessage(data)
      } catch {}
    }
  }, [onMessage])

  useEffect(() => {
    connect()
    return () => {
      clearTimeout(reconnectTimer.current)
      ws.current?.close()
    }
  }, [connect])

  return { connected }
}
