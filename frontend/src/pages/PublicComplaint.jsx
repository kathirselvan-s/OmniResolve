import { useState } from 'react'
import { Send, CheckCircle, Globe, Mail, MessageCircle, Mic, Smartphone, Share2 } from 'lucide-react'
import { submitComplaint, trackComplaint } from '../services/api'

const CHANNELS = [
  { id: 'web', label: 'Web', icon: Globe },
  { id: 'email', label: 'Email', icon: Mail },
  { id: 'sms', label: 'SMS', icon: MessageCircle },
  { id: 'voice', label: 'Voice', icon: Mic },
  { id: 'app', label: 'App', icon: Smartphone },
  { id: 'social', label: 'Social', icon: Share2 },
]

const STATUS_STEPS = ['received', 'in_review', 'resolved']
const STATUS_LABELS = { received: 'Received', in_review: 'In Review', escalated: 'Escalated', resolved: 'Resolved', closed: 'Closed' }

export default function PublicComplaint() {
  const [channel, setChannel] = useState('web')
  const [text, setText] = useState('')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [submitted, setSubmitted] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [showFields, setShowFields] = useState(false)
  const [trackRef, setTrackRef] = useState('')
  const [trackResult, setTrackResult] = useState(null)
  const [tab, setTab] = useState('submit') // submit | track

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!text.trim() || text.length < 10) { setError('Please describe your issue in at least 10 characters.'); return }
    setLoading(true); setError('')
    try {
      const res = await submitComplaint({ text, channel, customer_name: name || undefined, customer_email: email || undefined, customer_phone: phone || undefined })
      setSubmitted(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Submission failed. Please try again.')
    } finally { setLoading(false) }
  }

  const handleTrack = async (e) => {
    e.preventDefault()
    if (!trackRef.trim()) return
    try {
      const res = await trackComplaint(trackRef.trim().toUpperCase())
      setTrackResult(res.data)
    } catch { setTrackResult(null); setError('Reference number not found.') }
  }

  const stepIdx = (status) => STATUS_STEPS.indexOf(status === 'closed' ? 'resolved' : status)

  return (
    <div className="portal-wrap">
      <div className="portal-card">
        <div className="portal-logo">
          <div style={{ fontSize: '2rem', marginBottom: 8 }}>🏦</div>
          <h1>OmniResolve AI</h1>
          <p>Customer Complaint &amp; Service Portal</p>
        </div>

        {/* Tabs */}
        <div className="channel-tabs" style={{ marginBottom: 24 }}>
          {['submit', 'track'].map(t => (
            <button key={t} className={`channel-tab${tab === t ? ' active' : ''}`} onClick={() => { setTab(t); setError(''); setTrackResult(null) }}
              style={{ flex: 1, justifyContent: 'center' }}>
              {t === 'submit' ? 'Submit Complaint' : 'Track Status'}
            </button>
          ))}
        </div>

        {/* ── Submit Tab ── */}
        {tab === 'submit' && !submitted && (
          <form onSubmit={handleSubmit}>
            {/* Channel selector */}
            <div className="form-group">
              <label className="form-label">How are you contacting us?</label>
              <div className="channel-tabs" style={{ flexWrap: 'wrap' }}>
                {CHANNELS.map(({ id, label, icon: Icon }) => (
                  <button key={id} type="button"
                    className={`channel-tab${channel === id ? ' active' : ''}`}
                    onClick={() => setChannel(id)}>
                    <Icon size={14} />{label}
                  </button>
                ))}
              </div>
            </div>

            {/* Complaint text */}
            <div className="form-group">
              <label className="form-label">Describe your issue *</label>
              <textarea className="form-textarea" rows={5}
                placeholder="Please describe your complaint in detail — transaction IDs, amounts, dates, and any steps you've already taken…"
                value={text}
                onChange={e => { setText(e.target.value); if (e.target.value.length > 20) setShowFields(true) }}
              />
              {text.length > 0 && (
                <div className="text-xs text-muted" style={{ marginTop: 4 }}>
                  {text.length < 10 ? `${10 - text.length} more characters needed` :
                    text.length < 20 ? '✓ Good start — please add more detail' : '✓ Detail looks good'}
                </div>
              )}
            </div>

            {/* Progressive disclosure — show contact fields */}
            {showFields && (
              <div style={{ animation: 'fadeIn 0.3s ease' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                  <div className="form-group">
                    <label className="form-label">Your Name (optional)</label>
                    <input className="form-input" value={name} onChange={e => setName(e.target.value)} placeholder="Full name" />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Phone (optional)</label>
                    <input className="form-input" value={phone} onChange={e => setPhone(e.target.value)} placeholder="+91 …" />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">Email (optional)</label>
                  <input className="form-input" type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" />
                </div>
              </div>
            )}

            {error && <div className="compliance-flag" style={{ marginBottom: 12 }}>{error}</div>}

            <button className="btn btn-primary w-full" type="submit" disabled={loading} style={{ justifyContent: 'center', padding: '12px 0', fontSize: '0.9rem' }}>
              {loading ? <><div className="loader" style={{ width: 16, height: 16, borderWidth: 2 }} /> Submitting…</> : <><Send size={16} /> Submit Complaint</>}
            </button>
          </form>
        )}

        {/* ── Success ── */}
        {tab === 'submit' && submitted && (
          <div style={{ textAlign: 'center' }}>
            <CheckCircle size={52} color="var(--green)" style={{ margin: '0 auto 16px' }} />
            <h3 style={{ fontSize: '1.2rem', marginBottom: 8 }}>Complaint Received</h3>
            <p className="text-muted text-sm" style={{ marginBottom: 20 }}>{submitted.message}</p>
            <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border)', borderRadius: 10, padding: '16px 24px', marginBottom: 24 }}>
              <div className="text-xs text-muted">Reference Number</div>
              <div className="font-mono" style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--accent-blue-light)', letterSpacing: '0.1em' }}>
                {submitted.reference_number}
              </div>
              <div className="text-xs text-muted" style={{ marginTop: 4 }}>Save this for tracking your complaint</div>
            </div>
            {/* Status tracker */}
            <div className="status-tracker">
              {['Received', 'In Review', 'Resolved'].map((label, i) => (
                <div key={label} className="flex items-center" style={{ flex: 1 }}>
                  {i > 0 && <div className="status-line" style={{ flex: 1 }} />}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                    <div className={`status-dot ${i === 0 ? 'done' : i === 1 ? 'current' : ''}`}>{i === 0 ? '✓' : i + 1}</div>
                    <div className="status-step-label">{label}</div>
                  </div>
                </div>
              ))}
            </div>
            <button className="btn btn-ghost w-full" style={{ marginTop: 16, justifyContent: 'center' }}
              onClick={() => { setSubmitted(null); setText(''); setName(''); setEmail(''); setPhone(''); setShowFields(false) }}>
              Submit Another
            </button>
          </div>
        )}

        {/* ── Track Tab ── */}
        {tab === 'track' && (
          <form onSubmit={handleTrack}>
            <div className="form-group">
              <label className="form-label">Reference Number</label>
              <input className="form-input" value={trackRef} onChange={e => setTrackRef(e.target.value)}
                placeholder="OMR-20260429-XXXXXX" style={{ textTransform: 'uppercase', fontFamily: 'JetBrains Mono, monospace' }} />
            </div>
            {error && <div className="compliance-flag" style={{ marginBottom: 12 }}>{error}</div>}
            <button className="btn btn-primary w-full" type="submit" style={{ justifyContent: 'center', padding: '12px 0' }}>Track Status</button>

            {trackResult && (
              <div style={{ marginTop: 20 }}>
                <div className="divider" />
                <div className="flex items-center justify-between" style={{ marginBottom: 12 }}>
                  <span className="font-mono text-sm" style={{ color: 'var(--accent-blue-light)' }}>{trackResult.reference_number}</span>
                  <span className={`badge badge-${trackResult.status === 'resolved' ? 'low' : 'medium'}`}>{STATUS_LABELS[trackResult.status]}</span>
                </div>
                <p className="text-sm text-muted">{trackResult.message}</p>
                {trackResult.category && <p className="text-xs text-muted" style={{ marginTop: 6 }}>Category: {trackResult.category}</p>}
              </div>
            )}
          </form>
        )}

        <div className="text-xs text-muted" style={{ textAlign: 'center', marginTop: 24 }}>
          🔒 Your data is secure · Powered by OmniResolve AI v2
        </div>
      </div>
    </div>
  )
}
