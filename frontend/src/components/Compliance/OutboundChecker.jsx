import { useState } from 'react'
import { Shield, ShieldAlert, Loader, CheckCircle, XCircle, AlertTriangle } from 'lucide-react'
import { validateContent } from '../../services/api'

/**
 * OutboundChecker — allows agents to check a draft message for compliance
 * before sending. Shows flags and whether the message is compliant.
 *
 * Props:
 *   - initialMessage: string (optional pre-filled message)
 *   - onResult: (result) => void (optional callback)
 */
export default function OutboundChecker({ initialMessage = '', onResult }) {
  const [message, setMessage] = useState(initialMessage)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const check = async () => {
    if (!message.trim()) {
      setError('Please enter a message to check.')
      return
    }
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const res = await validateContent({ message })
      setResult(res.data)
      onResult?.(res.data)
    } catch (e) {
      setError('Compliance check failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const reset = () => {
    setResult(null)
    setError('')
    setMessage('')
  }

  return (
    <div className="card" style={{ padding: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
        <Shield size={18} color="#a78bfa" />
        <h4 style={{ fontSize: '0.95rem', fontWeight: 700 }}>Outbound Compliance Checker</h4>
      </div>

      <div className="form-group">
        <label className="form-label">Message to Check</label>
        <textarea
          className="form-textarea"
          value={message}
          onChange={e => setMessage(e.target.value)}
          placeholder="Paste the outbound message here to check for regulatory compliance…"
          rows={6}
          disabled={loading}
          style={{ resize: 'vertical' }}
        />
      </div>

      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        <button
          className="btn btn-primary"
          onClick={check}
          disabled={loading || !message.trim()}
        >
          {loading ? (
            <><Loader size={14} className="spin" /> Checking…</>
          ) : (
            <><Shield size={14} /> Check Compliance</>
          )}
        </button>
        {result && (
          <button className="btn btn-ghost btn-sm" onClick={reset}>
            Clear
          </button>
        )}
      </div>

      {error && (
        <div className="compliance-flag" style={{ marginTop: 12 }}>
          <AlertTriangle size={12} /> {error}
        </div>
      )}

      {result && (
        <div style={{ marginTop: 16 }}>
          {/* Overall verdict */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            padding: '12px 16px',
            borderRadius: 8,
            background: result.compliant ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
            border: `1px solid ${result.compliant ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
            marginBottom: 12,
          }}>
            {result.compliant
              ? <CheckCircle size={18} color="#10b981" />
              : <XCircle size={18} color="#ef4444" />
            }
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.9rem', color: result.compliant ? '#10b981' : '#ef4444' }}>
                {result.compliant ? 'Message is Compliant' : 'Compliance Issues Found'}
              </div>
              {result.reason && (
                <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                  {result.reason}
                </div>
              )}
            </div>
            <div style={{ marginLeft: 'auto', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
              Confidence: {Math.round((result.confidence || 0) * 100)}%
            </div>
          </div>

          {/* Flags */}
          {result.flags?.length > 0 && (
            <div>
              <div className="copilot-section-label">Issues Found</div>
              {result.flags.map((flag, i) => (
                <div key={i} className="compliance-flag" style={{ marginBottom: 6 }}>
                  <ShieldAlert size={12} /> {flag}
                </div>
              ))}
            </div>
          )}

          {/* Supervisor warning */}
          {result.requires_supervisor && (
            <div style={{
              marginTop: 10,
              padding: '8px 12px',
              borderRadius: 6,
              background: 'rgba(245, 158, 11, 0.1)',
              border: '1px solid rgba(245, 158, 11, 0.3)',
              fontSize: '0.8rem',
              color: 'var(--amber)',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}>
              <AlertTriangle size={12} />
              Supervisor review required before sending this message.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
