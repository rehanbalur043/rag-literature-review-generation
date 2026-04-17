'use client'
import { useRouter } from 'next/navigation'
import { removeToken } from '@/lib/auth'
import { BookOpen, LogOut } from 'lucide-react'

export default function Navbar({ title }: { title?: string }) {
  const router = useRouter()
  const logout = () => { removeToken(); router.push('/') }

  return (
    <nav className="bg-white border-b border-gray-100 px-6 py-3 flex items-center justify-between sticky top-0 z-50">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
          <BookOpen className="w-4 h-4 text-white" />
        </div>
        <div>
          <span className="font-semibold text-gray-900 text-sm">Explainable RAG</span>
          {title && <span className="text-gray-400 text-sm ml-2">/ {title}</span>}
        </div>
      </div>
      <button onClick={logout} className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-900 transition-colors">
        <LogOut className="w-4 h-4" /> Logout
      </button>
    </nav>
  )
}