'use client'
import { useEffect, useState, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { getDocuments } from '@/lib/api'
import { isAuthenticated } from '@/lib/auth'
import { Document } from '@/types'
import Navbar from '@/components/Navbar'
import DocumentCard from '@/components/DocumentCard'
import UploadZone from '@/components/UploadZone'
import { FileText, MessageSquare, BarChart3, BookOpen, Loader2, RefreshCw } from 'lucide-react'
import Link from 'next/link'

export default function WorkspacePage() {
  const { id } = useParams<{ id: string }>()
  const router  = useRouter()
  const [docs, setDocs]       = useState<Document[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getDocuments(id)
      setDocs(res.data)
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    if (!isAuthenticated()) { router.push('/'); return }
    load()
  }, [router, load])

  const navItems = [
    { href: `/workspace/${id}`,         icon: FileText,     label: 'Documents', active: true  },
    { href: `/workspace/${id}/survey`,  icon: BookOpen,     label: 'Survey',    active: false },
    { href: `/workspace/${id}/chat`,    icon: MessageSquare,label: 'Chat',      active: false },
    { href: `/workspace/${id}/admin`,   icon: BarChart3,    label: 'Admin',     active: false },
  ]

  const indexedCount = docs.filter(d => d.status === 'indexed').length

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar title="Documents" />
      <div className="max-w-5xl mx-auto px-6 py-6">
        {/* Tab navigation */}
        <div className="flex gap-1 bg-white border border-gray-100 rounded-xl p-1 mb-6 shadow-sm">
          {navItems.map(item => (
            <Link key={item.href} href={item.href}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors flex-1 justify-center
                ${item.active ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>
              <item.icon className="w-4 h-4" />{item.label}
            </Link>
          ))}
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: 'Total Documents', value: docs.length },
            { label: 'Indexed',         value: indexedCount },
            { label: 'Total Chunks',    value: docs.reduce((a, d) => a + d.chunk_count, 0) },
          ].map(s => (
            <div key={s.label} className="card text-center">
              <p className="text-2xl font-bold text-primary-600">{s.value}</p>
              <p className="text-xs text-gray-500 mt-1">{s.label}</p>
            </div>
          ))}
        </div>

        {/* Upload */}
        <div className="card mb-6">
          <h2 className="font-semibold text-gray-900 mb-4">Upload Documents</h2>
          <UploadZone workspaceId={id} onUploaded={load} />
        </div>

        {/* Document list */}
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-semibold text-gray-900">Documents ({docs.length})</h2>
          <button onClick={load} className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700">
            <RefreshCw className="w-3 h-3" /> Refresh
          </button>
        </div>
        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 text-primary-500 animate-spin" /></div>
        ) : docs.length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <FileText className="w-10 h-10 mx-auto mb-2" />
            <p>No documents yet. Upload one above.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {docs.map(doc => <DocumentCard key={doc.id} doc={doc} onDeleted={load} />)}
          </div>
        )}
      </div>
    </div>
  )
}