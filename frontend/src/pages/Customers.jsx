import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getCustomers } from '../services/api'
import { Search, ChevronRight } from 'lucide-react'

export default function Customers() {
  const navigate = useNavigate()
  const [customers, setCustomers] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)

  const fetch = async (s) => {
    setLoading(true)
    try {
      const res = await getCustomers({ search: s || undefined, limit: 100 })
      setCustomers(res.data)
    } catch {} finally { setLoading(false) }
  }

  useEffect(() => { fetch() }, [])
  useEffect(() => {
    const t = setTimeout(() => fetch(search), 400)
    return () => clearTimeout(t)
  }, [search])

  return (
    <div>
      <div className="page-header" style={{ paddingBottom: 16, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div><h2>Customers</h2><p>{customers.length} records</p></div>
        <div style={{ position: 'relative' }}>
          <Search size={13} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
          <input className="form-input" style={{ paddingLeft: 30, width: 240 }}
            placeholder="Search name, email, account…"
            value={search} onChange={e => setSearch(e.target.value)} />
        </div>
      </div>

      <div style={{ padding: '0 28px' }}>
        {loading
          ? <div style={{ padding: 40, textAlign: 'center' }}><div className="loader" style={{ margin: 'auto' }} /></div>
          : customers.length === 0
            ? <div className="text-muted text-sm" style={{ padding: 20 }}>No customers found</div>
            : (
              <table className="data-table">
                <thead>
                  <tr><th>Name</th><th>Email</th><th>Phone</th><th>Account</th><th>Risk Score</th><th>Since</th><th></th></tr>
                </thead>
                <tbody>
                  {customers.map(c => (
                    <tr key={c.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/customers/${c.id}`)}>
                      <td style={{ fontWeight: 600 }}>{c.name || '—'}</td>
                      <td className="text-muted">{c.email || '—'}</td>
                      <td className="text-muted">{c.phone || '—'}</td>
                      <td><span className="font-mono text-xs">{c.account_number || '—'}</span></td>
                      <td>
                        <span className={`badge ${c.risk_score > 0.7 ? 'badge-critical' : c.risk_score > 0.4 ? 'badge-high' : 'badge-low'}`}>
                          {(c.risk_score || 0).toFixed(2)}
                        </span>
                      </td>
                      <td className="text-xs text-muted">{new Date(c.created_at).toLocaleDateString()}</td>
                      <td><ChevronRight size={14} color="var(--text-muted)" /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
      </div>
    </div>
  )
}
