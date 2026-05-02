import { useState, useEffect } from 'react'
import { getKPIs, getCategoryTrend, getChannelDistribution, getSentimentHeatmap, getRootCause } from '../services/api'
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, Legend
} from 'recharts'

const COLORS = ['#3b82f6', '#8b5cf6', '#14b8a6', '#f97316', '#ec4899', '#22c55e']

function KPICard({ label, value, sub, accent }) {
  return (
    <div className="kpi-card" style={{ '--accent': accent || 'var(--accent-blue)' }}>
      <div className="kpi-value">{value ?? '—'}</div>
      <div className="kpi-label">{label}</div>
      {sub && <div className="kpi-delta">{sub}</div>}
    </div>
  )
}

const TT = ({ active, payload, label }) => active && payload?.length ? (
  <div className="card" style={{ padding: '8px 12px', fontSize: '0.75rem', border: '1px solid var(--border-bright)' }}>
    <div style={{ color: 'var(--text-muted)', marginBottom: 4 }}>{label}</div>
    {payload.map(p => <div key={p.dataKey} style={{ color: p.color }}>{p.name}: <b>{p.value}</b></div>)}
  </div>
) : null

export default function Analytics() {
  const [kpis, setKpis] = useState(null)
  const [trend, setTrend] = useState([])
  const [channels, setChannels] = useState([])
  const [rootCause, setRootCause] = useState([])
  const [days, setDays] = useState(30)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    Promise.all([
      getKPIs(days), getCategoryTrend(days), getChannelDistribution(days), getRootCause(days)
    ]).then(([k, t, c, r]) => {
      setKpis(k.data)
      // Pivot trend data by day
      const byDay = {}
      t.data.forEach(row => {
        byDay[row.day] = byDay[row.day] || { day: row.day }
        byDay[row.day][row.category || 'Unknown'] = row.count
      })
      setTrend(Object.values(byDay).slice(-30))
      setChannels(c.data)
      setRootCause(r.data)
    }).catch(() => {}).finally(() => setLoading(false))
  }, [days])

  const categories = [...new Set(trend.flatMap(d => Object.keys(d).filter(k => k !== 'day')))]

  return (
    <div>
      <div className="page-header" style={{ paddingBottom: 20, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <h2>Analytics</h2>
          <p>Complaint trends, SLA performance, and root cause clusters</p>
        </div>
        <div className="flex gap-2">
          {[7, 30, 90].map(d => (
            <button key={d} className={`btn ${days === d ? 'btn-primary' : 'btn-ghost'} btn-sm`} onClick={() => setDays(d)}>{d}d</button>
          ))}
        </div>
      </div>

      {/* KPIs */}
      <div className="analytics-kpis">
        <KPICard label="Total Complaints" value={kpis?.total_complaints} accent="var(--accent-blue)" />
        <KPICard label="Resolution Rate" value={kpis ? `${kpis.resolution_rate_pct}%` : '—'} accent="var(--green)" sub={kpis ? `${kpis.resolved_complaints} resolved` : ''} />
        <KPICard label="SLA Compliance" value={kpis ? `${kpis.sla_compliance_pct}%` : '—'} accent="var(--accent-teal)" sub={kpis ? `${kpis.sla_breaches} breaches` : ''} />
        <KPICard label="Escalation Rate" value={kpis ? `${kpis.escalation_rate_pct}%` : '—'} accent="var(--amber)" sub={kpis ? `${kpis.escalations} escalated` : ''} />
      </div>

      {loading && <div style={{ padding: 40, textAlign: 'center' }}><div className="loader" style={{ margin: 'auto' }} /></div>}

      {!loading && (
        <div className="charts-grid">
          {/* Category trend */}
          <div className="chart-card" style={{ gridColumn: 'span 2' }}>
            <div className="chart-title">Category Trend (Last {days} Days)</div>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={trend}>
                <XAxis dataKey="day" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                <Tooltip content={<TT />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {categories.map((cat, i) => (
                  <Line key={cat} type="monotone" dataKey={cat} stroke={COLORS[i % COLORS.length]} strokeWidth={2} dot={false} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Channel distribution */}
          <div className="chart-card">
            <div className="chart-title">Channel Distribution</div>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={channels} dataKey="count" nameKey="channel" cx="50%" cy="50%" outerRadius={80} label={({ channel, percent }) => `${channel} ${(percent * 100).toFixed(0)}%`}
                  labelLine={false} style={{ fontSize: 10 }}>
                  {channels.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Root cause clusters */}
          <div className="chart-card">
            <div className="chart-title">Root Cause Clusters (AI Detected)</div>
            {rootCause.length === 0 ? (
              <div className="text-muted text-sm" style={{ padding: '20px 0' }}>No clusters detected yet (need ≥3 similar complaints)</div>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={rootCause} layout="vertical">
                  <XAxis type="number" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                  <YAxis dataKey="root_cause" type="category" width={120} tick={{ fontSize: 9, fill: 'var(--text-muted)' }} />
                  <Tooltip content={<TT />} />
                  <Bar dataKey="count" fill="var(--accent-purple)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
