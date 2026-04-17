'use client'
import { useEffect, useState, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { getMetrics, getRetrievalTraces } from '@/lib/api'
import { isAuthenticated } from '@/lib/auth'
import { AdminMetrics } from '@/types'
import Navbar from '@/components/Navbar'
import { FileText, MessageSquare, BarChart3, BookOpen, Loader2, RefreshCw, Activity } from 'lucide-react'
import Link from 'next/link'

export default function AdminPage() {
  const { id } = useParams<{ id: string }>()
  const router  = useRouter()
  const [metrics, setMetrics]   = useState<AdminMetrics | null>(null)
  const [traces, setTraces]     = useState<unknown[]>([])
  const [loading, setLoading]   = useState(true)

  const navItems = [
    { href: `/workspace/${id}`,         icon: FileText,      label: 'Documents' },
    { href: `/workspace/${id}/survey`,  icon: BookOpen,      label: 'Survey' },
    { href: `/workspace/${id}/chat`,    icon: MessageSquare, label: 'Chat' },
    { href: `/workspace/${id}/admin`,   icon: BarChart3,     label: 'Admin',  active: true },
  ]

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [mRes, tRes] = await Promise.all([getMetrics(), getRetrievalTraces(id)])
      setMetrics(mRes.data)
      setTraces(tRes.data)
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    if (!isAuthenticated()) { router.push('/'); return }
    load()
  }, [router, load])

  const metricCards = metrics ? [
    { label: 'Documents',         value: metrics.total_documents,        color: 'text-blue-600',   bg: 'bg-blue-50' },
    { label: 'Chunks Indexed',    value: metrics.total_chunks,           color: 'text-purple-600', bg: 'bg-purple-50' },
    { label: 'Surveys',           value: metrics.total_surveys,          color: 'text-green-600',  bg: 'bg-green-50' },
    { label: 'Chat Messages',     value: metrics.total_chat_messages,    color: 'text-orange-600', bg: 'bg-orange-50' },
    { label: 'Retrieval Traces',  value: metrics.total_retrieval_traces, color: 'text-teal-600',   bg: 'bg-teal-50' },
    { label: 'Avg Groundedness',  value: `${Math.round(metrics.avg_groundedness_score * 100)}%`,
      color: 'text-primary-600', bg: 'bg-primary-50' },
  ] : []

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar title="Admin" />
      <div className="max-w-5xl mx-auto px-6 py-6">
        {/* Tabs */}
        <div className="flex gap-1 bg-white border border-gray-100 rounded-xl p-1 mb-6 shadow-sm">
          {navItems.map(item => (
            <Link key={item.href} href={item.href}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors flex-1 justify-center
                ${'active' in item && item.active ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>
              <item.icon className="w-4 h-4" />{item.label}
            </Link>
          ))}
        </div>

        <div className="flex items-center justify-between mb-6">
          <h1 className="text-xl font-bold text-gray-900">Admin Dashboard</h1>
          <button onClick={load} className="btn-secondary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 text-primary-500 animate-spin" /></div>
        ) : (
          <>
            {/* Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-8">
              {metricCards.map(m => (
                <div key={m.label} className="card text-center">
                  <div className={`inline-flex items-center justify-center w-10 h-10 rounded-lg ${m.bg} mb-2`}>
                    <Activity className={`w-5 h-5 ${m.color}`} />
                  </div>
                  <p className={`text-2xl font-bold ${m.color}`}>{m.value}</p>
                  <p className="text-xs text-gray-500 mt-1">{m.label}</p>
                </div>
              ))}
            </div>

            {/* Retrieval Traces */}
            <div className="card">
              <h2 className="font-semibold text-gray-900 mb-4">
                Retrieval Traces ({traces.length})
              </h2>
              {traces.length === 0 ? (
                <p className="text-gray-400 text-sm text-center py-8">No traces yet. Chat to generate retrieval traces.</p>
              ) : (
                <div className="space-y-3 max-h-96 overflow-y-auto">
                  {(traces as Array<{
                    id: string; query_original: string; query_rewritten: string;
                    latency_ms: number; created_at: string; scores: Record<string, number[]>
                  }>).map(t => (
                    <div key={t.id} className="bg-gray-50 rounded-lg p-4 text-sm">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-gray-800 truncate">{t.query_original}</p>
                          {t.query_rewritten !== t.query_original && (
                            <p className="text-gray-500 text-xs mt-0.5 truncate">
                              → {t.query_rewritten}
                            </p>
                          )}
                        </div>
                        <div className="flex-shrink-0 text-right">
                          <span className="badge-blue">{t.latency_ms}ms</span>
                        </div>
                      </div>
                      <p className="text-xs text-gray-400 mt-2">
                        {new Date(t.created_at).toLocaleString()}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}