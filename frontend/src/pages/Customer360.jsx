import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getCustomer360, updatePreferences } from '../services/api'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { ArrowLeft, Mail, Phone, CreditCard, AlertCircle } from 'lucide-react'

export default function Customer360() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('timeline')
  const [savingPrefs, setSavingPrefs] = useState(false)
  const [prefs, setPrefs] = useState({})

  useEffect(() => {
    setLoading(true)
    getCustomer360(id).then(r => {
      setData(r.data)
      setPrefs(r.data.preferences || {})
    }).catch(() => {}).finally(() => setLoading(false))
  }, [id])

  const savePrefs = async () => {
    setSavingPrefs(true)
    try { await updatePreferences(id, prefs) } catch {} finally { setSavingPrefs(false) }
  }

  if (loading) return <div style={{ padding: 40, textAlign: 'center' }}><div className="loader" style={{ margin: 'auto' }} /></div>
  if (!data) return <div style={{ padding: 40, color: 'var(--text-muted)' }}>Customer not found</div>

  const { customer, total_complaints, open_complaints, channels_used, sentiment_trend, complaint_history, communication_timeline, sla_compliance_rate, risk_score } = data

  const riskLabel = risk_score > 0.7 ? 'high' : risk_score > 0.4 ? 'medium' : 'low'

  return (
    <div>
      {/* C360 header */}
      <div className="c360-header">
        <button className="btn btn-ghost btn-sm" onClick={() => navigate('/customers')}><ArrowLeft size={14} /></button>
        <div className="c360-avatar">{(customer.name || 'C')[0].toUpperCase()}</div>
        <div style={{ flex: 1 }}>
          <div className="flex items-center gap-2" style={{ marginBottom: 4 }}>
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700 }}>{customer.name || 'Anonymous'}</h2>
            <span className={`risk-badge risk-${riskLabel}`}>Risk: {riskLabel.toUpperCase()}</span>
            {data.preferences?.dnc_status && <span className="badge badge-critical">DNC</span>}
          </div>
          <div className="flex gap-3" style={{ flexWrap: 'wrap' }}>
            {customer.email && <span className="text-xs text-muted flex items-center gap-1"><Mail size={11} />{customer.email}</span>}
            {customer.phone && <span className="text-xs text-muted flex items-center gap-1"><Phone size={11} />{customer.phone}</span>}
            {customer.account_number && <span className="text-xs text-muted flex items-center gap-1"><CreditCard size={11} />{customer.account_number}</span>}
          </div>
        </div>
        {/* Summary stats */}
        <div style={{ display: 'flex', gap: 20 }}>
          {[
            { label: 'Total', value: total_complaints },
            { label: 'Open', value: open_complaints, color: open_complaints > 0 ? 'var(--amber)' : 'var(--green)' },
            { label: 'SLA %', value: `${(sla_compliance_rate * 100).toFixed(0)}%`, color: sla_compliance_rate < 0.8 ? 'var(--red)' : 'var(--green)' },
            { label: 'Channels', value: channels_used.join(', ') || '—' },
          ].map(s => (
            <div key={s.label} style={{ textAlign: 'center' }}>
              <div style={{ fontWeight: 700, fontSize: '1.1rem', color: s.color || 'var(--text-primary)' }}>{s.value}</div>
              <div className="text-xs text-muted">{s.label}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Tabs */}
      <div className="channel-tabs" style={{ padding: '12px 24px', borderBottom: '1px solid var(--border)' }}>
        {['timeline', 'complaints', 'sentiment', 'preferences'].map(t => (
          <button key={t} className={`channel-tab${activeTab === t ? ' active' : ''}`} onClick={() => setActiveTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      <div style={{ padding: '20px 24px' }}>
        {/* Communication timeline */}
        {activeTab === 'timeline' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12, maxHeight: '60vh', overflowY: 'auto' }}>
            {communication_timeline.length === 0 && <div className="text-muted text-sm">No communication history</div>}
            {communication_timeline.map((m, i) => (
              <div key={i} style={{ display: 'flex', gap: 12, padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
                <div style={{ width: 36, height: 36, borderRadius: '50%', background: m.direction === 'inbound' ? 'rgba(59,130,246,0.2)' : 'rgba(139,92,246,0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                  {m.direction === 'inbound' ? '↙' : '↗'}
                </div>
                <div style={{ flex: 1 }}>
                  <div className="flex items-center gap-2">
                    <span className={`badge badge-${m.channel}`}>{m.channel}</span>
                    <span className="text-xs text-muted">{m.reference}</span>
                    <span className="text-xs text-muted" style={{ marginLeft: 'auto' }}>{new Date(m.timestamp).toLocaleString()}</span>
                  </div>
                  <div className="text-sm" style={{ marginTop: 4, color: 'var(--text-secondary)' }}>{m.content}</div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Complaint history */}
        {activeTab === 'complaints' && (
          <table className="data-table">
            <thead><tr><th>Reference</th><th>Channel</th><th>Category</th><th>Status</th><th>Priority</th><th>SLA</th><th>Created</th></tr></thead>
            <tbody>
              {complaint_history.map(c => (
                <tr key={c.id}>
                  <td><span className="font-mono text-xs" style={{ color: 'var(--accent-blue-light)' }}>{c.reference_number}</span></td>
                  <td><span className={`badge badge-${c.channel}`}>{c.channel}</span></td>
                  <td>{c.category || '—'}</td>
                  <td><span className={`badge ${c.status === 'resolved' ? 'badge-low' : 'badge-medium'}`}>{c.status}</span></td>
                  <td><span className={`badge badge-${c.priority}`}>{c.priority}</span></td>
                  <td><span className={`badge ${c.sla_status === 'breached' ? 'badge-critical' : 'badge-low'}`}>{c.sla_status}</span></td>
                  <td className="text-xs text-muted">{new Date(c.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {/* Sentiment trend */}
        {activeTab === 'sentiment' && (
          <div>
            <div className="chart-title">Sentiment Trend Over Time</div>
            {sentiment_trend.length === 0
              ? <div className="text-muted text-sm">Not enough data</div>
              : (
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={sentiment_trend}>
                    <XAxis dataKey="date" tickFormatter={d => d?.slice(0, 10)} tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                    <YAxis domain={[-1, 1]} tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                    <Tooltip formatter={(v) => v.toFixed(2)} />
                    <Line type="monotone" dataKey="score" stroke="var(--accent-blue)" strokeWidth={2} dot={{ r: 4, fill: 'var(--accent-blue)' }} />
                  </LineChart>
                </ResponsiveContainer>
              )}
          </div>
        )}

        {/* Preferences */}
        {activeTab === 'preferences' && (
          <div style={{ maxWidth: 480 }}>
            {[
              { key: 'preferred_channel', label: 'Preferred Channel', opts: ['web', 'email', 'sms', 'app'] },
              { key: 'preferred_language', label: 'Language', opts: ['en', 'hi', 'ta', 'te', 'mr'] },
              { key: 'communication_time', label: 'Best Time to Contact', opts: ['morning', 'afternoon', 'evening'] },
            ].map(({ key, label, opts }) => (
              <div key={key} className="form-group">
                <label className="form-label">{label}</label>
                <select className="form-select" value={prefs[key] || ''} onChange={e => setPrefs(p => ({ ...p, [key]: e.target.value }))}>
                  {opts.map(o => <option key={o} value={o}>{o}</option>)}
                </select>
              </div>
            ))}
            {[
              { key: 'marketing_consent', label: 'Marketing Consent' },
              { key: 'transactional_consent', label: 'Transactional Consent' },
              { key: 'dnc_registered', label: 'DNC Registered (Do Not Contact)' },
            ].map(({ key, label }) => (
              <div key={key} className="form-group flex items-center gap-3">
                <input type="checkbox" id={key} checked={!!prefs[key]} onChange={e => setPrefs(p => ({ ...p, [key]: e.target.checked }))} style={{ width: 16, height: 16 }} />
                <label htmlFor={key} className="form-label" style={{ margin: 0 }}>{label}</label>
              </div>
            ))}
            <button className="btn btn-primary" onClick={savePrefs} disabled={savingPrefs}>
              {savingPrefs ? 'Saving…' : 'Save Preferences'}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
