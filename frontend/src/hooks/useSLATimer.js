import { useState, useEffect } from 'react'

export function useSLATimer(secondsToBreach) {
  const [remaining, setRemaining] = useState(secondsToBreach)

  useEffect(() => {
    setRemaining(secondsToBreach)
    const interval = setInterval(() => setRemaining(r => r - 1), 1000)
    return () => clearInterval(interval)
  }, [secondsToBreach])

  const status = remaining <= 0 ? 'breached' : remaining < 3600 ? 'at-risk' : 'on-track'

  const fmt = (secs) => {
    if (secs <= 0) return 'BREACHED'
    const h = Math.floor(secs / 3600)
    const m = Math.floor((secs % 3600) / 60)
    const s = secs % 60
    if (h > 0) return `${h}h ${m}m`
    return `${m}m ${s}s`
  }

  return { remaining, status, formatted: fmt(remaining) }
}
