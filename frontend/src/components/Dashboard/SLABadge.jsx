import { useSLATimer } from '../../hooks/useSLATimer'
import { Clock } from 'lucide-react'

export function SLABadge({ slaStatus }) {
  const cls = { breached: 'badge-critical', at_risk: 'badge-high', on_track: 'badge-low' }[slaStatus] || 'badge-medium'
  const label = { breached: '⚡ Breached', at_risk: '⚠ At Risk', on_track: '✓ On Track' }[slaStatus] || slaStatus
  return <span className={`badge ${cls}`}>{label}</span>
}

export function SLATimer({ secondsToBreach }) {
  const { formatted, status } = useSLATimer(secondsToBreach ?? 86400)
  return (
    <div className={`sla-timer ${status}`}>
      <Clock size={12} />
      {formatted}
    </div>
  )
}

export function SLAProgressBar({ secondsToBreach, totalSeconds }) {
  const { remaining, status } = useSLATimer(secondsToBreach ?? 86400)
  const total = totalSeconds ?? 86400
  const pct = Math.max(0, Math.min(100, (remaining / total) * 100))
  return (
    <div className="sla-bar">
      <div className={`sla-bar-fill ${status}`} style={{ width: `${pct}%` }} />
    </div>
  )
}
