import { useState, useEffect } from 'react'
import { getRegulatoryReport, getAuditTrail } from '../services/api'
import { Download, Shield } from 'lucide-react'

const PERIODS = ['monthly', 'quarterly', 'annual']

export default function Regulatory() {
  const [period, setPeriod] = useState('monthly')
  const [report, setReport] = useState(null)
  const [audit, setAudit] = useState([])
  const [tab, setTab] = useState('report')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (tab === 'report') {
      setLoading(true)
      getRegulatoryReport(period).then(r => setReport(r.data)).catch(() => {}).finally(() => setLoading(false))
    } else {
      setLoading(true)
      getAuditTrail({ limit: 100 }).then(r => setAudit(r.data)).catch(() => {}).finally(() => setLoading(false))
    }
  }, [period, tab])

  const downloadCSV = async () => {
    try {
      const res = await getRegulatoryReport(period, 'csv')
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }))
      const a = document.createElement('a')
      a.href = url; a.download = `omniresolve_regulatory_${period}.csv`; a.click()
    } catch {}
  }

  const metric = (label, value, highlight) => (
    <div key={label} className="kpi-card" style={{ '--accent': highlight || 'var(--accent-blue)' }}>
      <div className="kpi-value" style={{ fontSize: '1.6rem' }}>{value ?? '—'}</div>
      <div className="kpi-label">{label}</div>
    </div>
  )

  return (
    <div>
      <div className="page-header" style={{ paddingBottom: 16, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <div className="flex items-center gap-2"><Shield size={20} color="var(--accent-blue)" /><h2>Regulatory &amp; Compliance</h2></div>
          <p>RBI Banking Ombudsman-compliant reports and audit trail</p>
        </div>
        <div className="flex gap-2 items-center">
          {tab === 'report' && PERIODS.map(p => (
            <button key={p} className={`btn ${period === p ? 'btn-primary' : 'btn-ghost'} btn-sm`} onClick={() => setPeriod(p)}>{p}</button>
          ))}
          <button className="btn btn-ghost btn-sm" onClick={() => setTab(t => t === 'report' ? 'audit' : 'report')}>
            {tab === 'report' ? 'Audit Trail →' : '← Report'}
          </button>
          {tab === 'report' && <button className="btn btn-ghost btn-sm" onClick={downloadCSV}><Download size={13} /> CSV</button>}
        </div>
      </div>

      {loading && <div style={{ padding: 40, textAlign: 'center' }}><div className="loader" style={{ margin: 'auto' }} /></div>}

      {/* Report */}
      {!loading && tab === 'report' && report && (
        <div style={{ padding: '0 28px' }}>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: 16 }}>
            Period: {report.from_date?.slice(0, 10)} → {report.to_date?.slice(0, 10)} · Generated: {report.generated_at?.slice(0, 19).replace('T', ' ')}
          </div>
          <div className="kpi-grid">
            {metric('Total Complaints', report.total_complaints)}
            {metric('Resolved', report.resolved_complaints, 'var(--green)')}
            {metric('Resolution Rate', `${report.resolution_rate_pct}%`, report.resolution_rate_pct >= 80 ? 'var(--green)' : 'var(--red)')}
            {metric('SLA Compliance', `${report.sla_compliance_pct}%`, report.sla_compliance_pct >= 90 ? 'var(--green)' : 'var(--amber)')}
            {metric('SLA Breaches', report.sla_breaches, report.sla_breaches > 0 ? 'var(--red)' : 'var(--green)')}
            {metric('Escalations', report.escalated_complaints, 'var(--amber)')}
            {metric('Pending >30 Days', report.pending_beyond_30_days, report.pending_beyond_30_days > 0 ? 'var(--red)' : 'var(--green)')}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginTop: 8 }}>
            <div className="card">
              <div className="card-title">By Category</div>
              <table className="data-table">
                <thead><tr><th>Category</th><th>Count</th></tr></thead>
                <tbody>
                  {Object.entries(report.complaints_by_category || {}).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                    <tr key={k}><td>{k}</td><td style={{ fontWeight: 600 }}>{v}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card">
              <div className="card-title">By Channel</div>
              <table className="data-table">
                <thead><tr><th>Channel</th><th>Count</th></tr></thead>
                <tbody>
                  {Object.entries(report.complaints_by_channel || {}).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                    <tr key={k}><td><span className={`badge badge-${k}`}>{k}</span></td><td style={{ fontWeight: 600 }}>{v}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Audit trail */}
      {!loading && tab === 'audit' && (
        <div style={{ padding: '0 28px' }}>
          <table className="data-table">
            <thead><tr><th>Event</th><th>Outcome</th><th>Agent</th><th>Details</th><th>Time</th></tr></thead>
            <tbody>
              {audit.length === 0
                ? <tr><td colSpan={5} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: 20 }}>No audit records</td></tr>
                : audit.map(a => (
                  <tr key={a.id}>
                    <td><span className="badge badge-medium">{a.event_type}</span></td>
                    <td><span className={`badge ${a.outcome === 'approved' ? 'badge-low' : 'badge-critical'}`}>{a.outcome}</span></td>
                    <td className="text-muted text-xs">{a.agent_id || 'system'}</td>
                    <td className="text-xs text-muted">{a.details ? JSON.stringify(a.details).slice(0, 60) : '—'}</td>
                    <td className="text-xs text-muted">{new Date(a.created_at).toLocaleString()}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
