import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Filter, Search, RefreshCw, Send, ArrowUpCircle, Bot, MessageSquare } from 'lucide-react'
import { getComplaints, getComplaint, getComplaintMessages, getCopilot, updateStatus } from '../services/api'
import { SLABadge, SLATimer } from '../components/Dashboard/SLABadge'
import AgentCopilot from '../components/Dashboard/AgentCopilot'
import EscalationModal from '../components/Dashboard/EscalationModal'

const CHANNELS = ['all', 'web', 'email', 'sms', 'voice', 'social']
const PRIORITIES = ['all', 'critical', 'high', 'medium', 'low']
const STATUSES = ['all', 'received', 'in_review', 'escalated', 'resolved']

function ComplaintCard({ c, selected, onClick }) {
  const borderCls = c.sla_status === 'breached' ? ' breached' : c.sla_status === 'at_risk' ? ' at-risk' : ''
  return (
    <div className={`complaint-card${selected ? ' selected' : ''}${borderCls}`} onClick={onClick}>
      <div className="flex items-center justify-between">
        <span className="ref">{c.reference_number}</span>
        <span className={`badge badge-${c.priority}`}>{c.priority}</span>
      </div>
      <div className="preview">{c.body || c.category || '—'}</div>
      <div className="meta">
        <span className={`badge badge-${c.channel}`}>{c.channel}</span>
        {c.sentiment_label && <span className={`badge badge-${c.sentiment_label}`}>{c.sentiment_label}</span>}
        <SLABadge slaStatus={c.sla_status} />
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [complaints, setComplaints] = useState([])
  const [selected, setSelected] = useState(null)
  const [detail, setDetail] = useState(null)
  const [messages, setMessages] = useState([])
  const [copilot, setCopilot] = useState(null)
  const [copilotLoading, setCopilotLoading] = useState(false)
  const [showEscalate, setShowEscalate] = useState(false)
  const [replyText, setReplyText] = useState('')
  const [filters, setFilters] = useState({ channel: 'all', priority: 'all', status: 'all', search: '' })
  const [loading, setLoading] = useState(true)

  const fetchComplaints = useCallback(async () => {
    setLoading(true)
    try {
      const params = {}
      if (filters.channel !== 'all') params.channel = filters.channel
      if (filters.priority !== 'all') params.priority = filters.priority
      if (filters.status !== 'all') params.status = filters.status
      const res = await getComplaints(params)
      setComplaints(res.data)
    } catch { } finally { setLoading(false) }
  }, [filters])

  useEffect(() => { fetchComplaints() }, [fetchComplaints])

  const openComplaint = async (c) => {
    setSelected(c.id)
    setDetail(null)
    setCopilot(null)
    setReplyText('')
    try {
      const [d, msgs] = await Promise.all([getComplaint(c.id), getComplaintMessages(c.id)])
      setDetail(d.data)
      setMessages(msgs.data)
    } catch { }
  }

  const loadCopilot = async () => {
    if (!selected) return
    setCopilotLoading(true)
    try {
      const res = await getCopilot(selected)
      setCopilot(res.data)
    } catch { } finally { setCopilotLoading(false) }
  }

  const markInReview = async () => {
    if (!selected) return
    await updateStatus(selected, { status: 'in_review' })
    fetchComplaints()
  }

  const markResolved = async () => {
    if (!selected) return
    await updateStatus(selected, { status: 'resolved' })
    fetchComplaints()
  }

  const filtered = complaints.filter(c =>
    filters.search ? (c.reference_number?.toLowerCase().includes(filters.search.toLowerCase()) ||
      c.category?.toLowerCase().includes(filters.search.toLowerCase())) : true
  )

  const breachCount = complaints.filter(c => c.sla_status === 'breached').length

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* Header */}
      <div className="page-header" style={{ paddingBottom: 16, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2>Agent Dashboard</h2>
          <p>{complaints.length} complaints{breachCount > 0 && <span style={{ color: 'var(--red)', marginLeft: 8 }}>⚡ {breachCount} SLA breached</span>}</p>
        </div>
        <div className="flex gap-2 items-center flex-wrap">
          {/* Search */}
          <div style={{ position: 'relative' }}>
            <Search size={13} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input className="form-input" style={{ paddingLeft: 30, width: 200 }}
              placeholder="Search…" value={filters.search}
              onChange={e => setFilters(f => ({ ...f, search: e.target.value }))} />
          </div>
          {/* Filters */}
          {[{ key: 'channel', opts: CHANNELS }, { key: 'priority', opts: PRIORITIES }, { key: 'status', opts: STATUSES }].map(({ key, opts }) => (
            <select key={key} className="form-select" style={{ width: 120 }}
              value={filters[key]} onChange={e => setFilters(f => ({ ...f, [key]: e.target.value }))}>
              {opts.map(o => <option key={o} value={o}>{o === 'all' ? `All ${key}s` : o}</option>)}
            </select>
          ))}
          <button className="btn btn-ghost btn-sm" onClick={fetchComplaints}><RefreshCw size={13} /></button>
        </div>
      </div>

      {/* Main grid */}
      <div className="complaint-grid" style={{ flex: 1, overflow: 'hidden' }}>
        {/* List */}
        <div className="complaint-list">
          {loading && <div style={{ padding: 20, textAlign: 'center' }}><div className="loader" style={{ margin: 'auto' }} /></div>}
          {!loading && filtered.length === 0 && <div style={{ padding: 20, color: 'var(--text-muted)', textAlign: 'center' }}>No complaints found</div>}
          {filtered.map(c => (
            <ComplaintCard key={c.id} c={c} selected={selected === c.id}
              onClick={() => openComplaint(c)} />
          ))}
        </div>

        {/* Detail panel */}
        <div className="detail-panel">
          {!detail ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: 12, color: 'var(--text-muted)' }}>
              <MessageSquare size={40} strokeWidth={1} />
              <p>Select a complaint to view details</p>
            </div>
          ) : (
            <>
              {/* Detail header */}
              <div className="detail-header">
                <div style={{ flex: 1 }}>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs" style={{ color: 'var(--accent-blue-light)' }}>{detail.reference_number}</span>
                    <span className={`badge badge-${detail.priority}`}>{detail.priority}</span>
                    <span className={`badge badge-${detail.channel}`}>{detail.channel}</span>
                    <SLABadge slaStatus={detail.sla_status} />
                  </div>
                  <div className="text-sm" style={{ marginTop: 6, color: 'var(--text-secondary)' }}>
                    {detail.category}{detail.subcategory ? ` · ${detail.subcategory}` : ''} · {new Date(detail.created_at).toLocaleString()}
                  </div>
                </div>
                {/* Actions */}
                <div className="flex gap-2">
                  <button className="btn btn-ghost btn-sm" onClick={markInReview}>In Review</button>
                  <button className="btn btn-ghost btn-sm" style={{ color: 'var(--green)' }} onClick={markResolved}>✓ Resolve</button>
                  <button className="btn btn-danger btn-sm" onClick={() => setShowEscalate(true)}><ArrowUpCircle size={13} />Escalate</button>
                  <button className="btn btn-ghost btn-sm" onClick={loadCopilot} disabled={copilotLoading}>
                    <Bot size={13} />{copilotLoading ? '…' : 'AI Assist'}
                  </button>
                </div>
              </div>

              <div className="detail-body">
                {/* AI Copilot */}
                {copilot && <AgentCopilot data={copilot} onUseDraft={(t) => setReplyText(t)} />}

                {/* Conversation timeline */}
                <div className="conversation-timeline">
                  {messages.map(m => (
                    <div key={m.id} className={`msg-bubble msg-${m.direction}`}>
                      <div>{m.content}</div>
                      <div className="msg-meta">{m.sender_type} · {new Date(m.created_at).toLocaleString()}</div>
                    </div>
                  ))}
                </div>

                {/* Reply box */}
                <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border)', background: 'var(--bg-secondary)', display: 'flex', gap: 10 }}>
                  <textarea className="draft-editor" style={{ minHeight: 60, flex: 1 }}
                    placeholder="Type a response…" value={replyText}
                    onChange={e => setReplyText(e.target.value)} />
                  <button className="btn btn-primary" style={{ alignSelf: 'flex-end' }}>
                    <Send size={14} /> Send
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {showEscalate && selected && (
        <EscalationModal
          complaintId={selected}
          onClose={() => setShowEscalate(false)}
          onSuccess={() => { setShowEscalate(false); fetchComplaints() }}
        />
      )}
    </div>
  )
}
