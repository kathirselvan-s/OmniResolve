import { useState } from 'react'
import { AlertTriangle, ArrowUpCircle, X } from 'lucide-react'
import { escalateComplaint } from '../../services/api'

export default function EscalationModal({ complaintId, onClose, onSuccess }) {
  const [to, setTo] = useState('supervisor')
  const [reason, setReason] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const targets = ['supervisor', 'fraud_team', 'legal', 'senior_agent', 'branch_manager']

  const submit = async () => {
    if (!reason.trim()) { setError('Please provide a reason'); return }
    setLoading(true)
    try {
      await escalateComplaint(complaintId, { escalated_to: to, reason })
      onSuccess?.()
      onClose?.()
    } catch (e) {
      setError(e.response?.data?.detail || 'Escalation failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)',
      display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000
    }}>
      <div className="card" style={{ width: 440, maxWidth: '90vw' }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 20 }}>
          <div className="flex items-center gap-2">
            <AlertTriangle size={18} color="var(--amber)" />
            <h3 style={{ fontSize: '1rem', fontWeight: 700 }}>Escalate Complaint</h3>
          </div>
          <button className="btn btn-ghost btn-sm" onClick={onClose}><X size={14} /></button>
        </div>

        <div className="form-group">
          <label className="form-label">Escalate To</label>
          <select className="form-select" value={to} onChange={e => setTo(e.target.value)}>
            {targets.map(t => <option key={t} value={t}>{t.replace(/_/g, ' ').toUpperCase()}</option>)}
          </select>
        </div>

        <div className="form-group">
          <label className="form-label">Reason</label>
          <textarea className="form-textarea" value={reason}
            onChange={e => setReason(e.target.value)}
            placeholder="Describe why this complaint needs escalation…" />
        </div>

        {error && <div className="compliance-flag" style={{ marginBottom: 12 }}><AlertTriangle size={12} />{error}</div>}

        <div className="flex gap-2" style={{ justifyContent: 'flex-end' }}>
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-danger" onClick={submit} disabled={loading}>
            <ArrowUpCircle size={14} /> {loading ? 'Escalating…' : 'Escalate'}
          </button>
        </div>
      </div>
    </div>
  )
}
