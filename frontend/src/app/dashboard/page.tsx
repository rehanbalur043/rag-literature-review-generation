'use client'
import { useEffect, useState, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { getWorkspaces, createWorkspace, deleteWorkspace } from '@/lib/api'
import { isAuthenticated } from '@/lib/auth'
import { Workspace } from '@/types'
import Navbar from '@/components/Navbar'
import { Plus, FolderOpen, Trash2, ArrowRight, Loader2 } from 'lucide-react'

export default function DashboardPage() {
  const router = useRouter()
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [loading, setLoading]       = useState(true)
  const [creating, setCreating]     = useState(false)
  const [showForm, setShowForm]     = useState(false)
  const [form, setForm]             = useState({ name: '', description: '' })

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getWorkspaces()
      setWorkspaces(res.data)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!isAuthenticated()) { router.push('/'); return }
    load()
  }, [router, load])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreating(true)
    try {
      await createWorkspace(form.name, form.description)
      setForm({ name: '', description: '' })
      setShowForm(false)
      load()
    } finally {
      setCreating(false)
    }
  }

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Delete workspace "${name}"? This will remove all documents and surveys.`)) return
    await deleteWorkspace(id)
    load()
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar title="Workspaces" />
      <main className="max-w-5xl mx-auto px-6 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Your Workspaces</h1>
            <p className="text-gray-500 text-sm mt-1">Each workspace holds documents, surveys, and chats</p>
          </div>
          <button onClick={() => setShowForm(p => !p)} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> New Workspace
          </button>
        </div>

        {showForm && (
          <div className="card mb-6">
            <h3 className="font-semibold mb-4">Create Workspace</h3>
            <form onSubmit={handleCreate} className="space-y-3">
              <input className="input" placeholder="Workspace name" value={form.name}
                onChange={e => setForm(p => ({ ...p, name: e.target.value }))} required />
              <input className="input" placeholder="Description (optional)" value={form.description}
                onChange={e => setForm(p => ({ ...p, description: e.target.value }))} />
              <div className="flex gap-2">
                <button type="submit" className="btn-primary flex items-center gap-2" disabled={creating}>
                  {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : null} Create
                </button>
                <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
              </div>
            </form>
          </div>
        )}

        {loading ? (
          <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 text-primary-500 animate-spin" /></div>
        ) : workspaces.length === 0 ? (
          <div className="text-center py-16">
            <FolderOpen className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">No workspaces yet. Create one to get started.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {workspaces.map(ws => (
              <div key={ws.id} className="card hover:shadow-md transition-shadow cursor-pointer group"
                onClick={() => router.push(`/workspace/${ws.id}`)}>
                <div className="flex items-start justify-between">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                    <FolderOpen className="w-5 h-5 text-primary-600" />
                  </div>
                  <button onClick={e => { e.stopPropagation(); handleDelete(ws.id, ws.name) }}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-400 hover:text-red-500 transition-all">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <h3 className="font-semibold text-gray-900 mt-3">{ws.name}</h3>
                {ws.description && <p className="text-sm text-gray-500 mt-1 line-clamp-2">{ws.description}</p>}
                <div className="flex items-center justify-between mt-4">
                  <span className="text-xs text-gray-400">{new Date(ws.created_at).toLocaleDateString()}</span>
                  <ArrowRight className="w-4 h-4 text-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}