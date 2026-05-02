import { ShieldOff, ShieldCheck } from 'lucide-react'

/**
 * DNCBadge — displays Do Not Contact status for a customer.
 * Props:
 *   - registered: boolean — true if customer is on DNC list
 *   - channel: string — channel being checked (optional)
 *   - size: 'sm' | 'md' (default 'md')
 */
export default function DNCBadge({ registered, channel, size = 'md' }) {
  const iconSize = size === 'sm' ? 12 : 16

  if (registered) {
    return (
      <span
        className="badge badge-critical"
        title={channel ? `DNC registered — cannot contact via ${channel}` : 'Do Not Contact registered'}
        style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}
      >
        <ShieldOff size={iconSize} />
        DNC Registered
      </span>
    )
  }

  return (
    <span
      className="badge badge-low"
      title={channel ? `Contact allowed via ${channel}` : 'Contact allowed'}
      style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}
    >
      <ShieldCheck size={iconSize} />
      Contactable
    </span>
  )
}
