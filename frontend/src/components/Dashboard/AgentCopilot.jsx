import { useState } from 'react'
import { Bot, ChevronDown, ChevronUp, Zap, AlertTriangle, Copy, Check } from 'lucide-react'
import { validateContent } from '../../services/api'

export default function AgentCopilot({ data, onUseDraft }) {
  const [open, setOpen] = useState(true)
  const [copied, setCopied] = useState(false)
  const [checking, setChecking] = useState(false)
  const [checkResult, setCheckResult] = useState(null)
  const [draft, setDraft] = useState(data?.suggested_response || '')

  if (!data) return null

  const copyDraft = () => {
    navigator.clipboard.writeText(draft)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const checkCompliance = async () => {
    setChecking(true)
    try {
      const res = await validateContent({ message: draft })
      setCheckResult(res.data)
    } catch {
      setCheckResult({ compliant: false, flags: ['Compliance check unavailable'], reason: 'Network error' })
    } finally {
      setChecking(false)
    }
  }

  const urgencyColor = { immediate: 'var(--red)', within_hour: 'var(--amber)', within_day: 'var(--green)' }

  return (
    <div className="copilot-panel">
      <div className="copilot-header" onClick={() => setOpen(o => !o)}>
        <Bot size={16} color="#a78bfa" />
        <h4>Agent Copilot — AI Assist</h4>
        <div style={{ marginLeft: 'auto' }}>
          {open ? <ChevronUp size={14} color="#a78bfa" /> : <ChevronDown size={14} color="#a78bfa" />}
        </div>
      </div>

      {open && (
        <div className="copilot-body">

          {/* Conversation summary */}
          {data.conversation_summary && (
            <div>
              <div className="copilot-section-label">Summary</div>
              <p className="text-sm" style={{ color: 'var(--text-secondary)', lineHeight: 1.7 }}>
                {data.conversation_summary}
              </p>
            </div>
          )}

          {/* Compliance flags */}
          {(data.compliance_flags?.length > 0 || checkResult?.flags?.length > 0) && (
            <div>
              <div className="copilot-section-label">⚠ Compliance Flags</div>
              {[...(data.compliance_flags || []), ...(checkResult?.flags || [])].map((f, i) => (
                <div key={i} className="compliance-flag"><AlertTriangle size={12} />{f}</div>
              ))}
            </div>
          )}

          {/* Knowledge snippets */}
          {data.knowledge_snippets?.length > 0 && (
            <div>
              <div className="copilot-section-label">Knowledge Base</div>
              {data.knowledge_snippets.map((s, i) => (
                <div key={i} className="text-xs text-muted" style={{ marginBottom: 4, paddingLeft: 8, borderLeft: '2px solid var(--border-bright)' }}>{s}</div>
              ))}
            </div>
          )}

          {/* Next-best actions */}
          {data.next_best_actions?.length > 0 && (
            <div>
              <div className="copilot-section-label">Next Best Actions</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {data.next_best_actions.map((a, i) => (
                  <div key={i} className={`action-chip ${a.urgency === 'immediate' ? 'immediate' : ''}`}
                    style={{ borderLeftColor: urgencyColor[a.urgency] }}>
                    <Zap size={11} style={{ color: urgencyColor[a.urgency] }} />
                    <span>{a.action}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Draft response */}
          <div>
            <div className="copilot-section-label" style={{ display: 'flex', justifyContent: 'space-between' }}>
              Draft Response
              <button className="btn btn-ghost btn-sm" onClick={copyDraft}>
                {copied ? <Check size={11} /> : <Copy size={11} />} {copied ? 'Copied' : 'Copy'}
              </button>
            </div>
            <textarea
              className="draft-editor"
              value={draft}
              onChange={e => setDraft(e.target.value)}
            />
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button className="btn btn-ghost btn-sm" onClick={checkCompliance} disabled={checking}>
                {checking ? '...' : 'Check Compliance'}
              </button>
              {checkResult && (
                <span className={`badge ${checkResult.compliant ? 'badge-low' : 'badge-critical'}`}>
                  {checkResult.compliant ? '✓ Compliant' : '✗ Non-Compliant'}
                </span>
              )}
              <button className="btn btn-primary btn-sm" style={{ marginLeft: 'auto' }}
                onClick={() => onUseDraft?.(draft)}>
                Use Draft
              </button>
            </div>
          </div>

        </div>
      )}
    </div>
  )
}
