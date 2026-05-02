import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, BarChart3, Users, FileText,
  Shield, Wifi, WifiOff, ExternalLink
} from 'lucide-react'
import { useWebSocket } from '../../hooks/useWebSocket'
import { useState, useCallback } from 'react'

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/customers', label: 'Customers', icon: Users },
  { to: '/regulatory', label: 'Regulatory', icon: Shield },
]

export default function Layout() {
  const [wsEvents, setWsEvents] = useState([])
  const [breachCount, setBreachCount] = useState(0)

  const handleMessage = useCallback((data) => {
    setWsEvents(prev => [data, ...prev].slice(0, 20))
    if (data.type === 'sla_breach') setBreachCount(c => c + 1)
  }, [])

  const { connected } = useWebSocket(handleMessage)

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h1>OmniResolve</h1>
          <span>AI v2 · Agent Workspace</span>
        </div>

        <nav className="nav-section">
          <div className="nav-label">Navigation</div>
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
            >
              <Icon size={16} />
              {label}
              {label === 'Dashboard' && breachCount > 0 && (
                <span className="nav-badge">{breachCount}</span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="nav-section" style={{ marginTop: 'auto', paddingBottom: 16 }}>
          <div className="nav-label">Quick Access</div>
          <a
            href="/submit-complaint"
            target="_blank"
            rel="noreferrer"
            className="nav-item"
          >
            <ExternalLink size={16} /> Public Portal
          </a>
          <div className="nav-item" style={{ cursor: 'default' }}>
            {connected ? <Wifi size={16} color="var(--green)" /> : <WifiOff size={16} color="var(--red)" />}
            <span className={`ws-dot${connected ? '' : ' offline'}`} style={{ marginRight: 4 }} />
            {connected ? 'Live' : 'Reconnecting…'}
          </div>
        </div>
      </aside>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}
