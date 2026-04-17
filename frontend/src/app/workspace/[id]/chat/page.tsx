'use client'
import { useEffect, useState, useRef, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { chatQuery, getSessionMessages } from '@/lib/api'
import { isAuthenticated } from '@/lib/auth'
import { ChatMessage as CM } from '@/types'
import Navbar from '@/components/Navbar'
import ChatMessageComponent from '@/components/ChatMessage'
import { FileText, MessageSquare, BarChart3, BookOpen, Send, Loader2 } from 'lucide-react'
import Link from 'next/link'

export default function ChatPage() {
  const { id } = useParams<{ id: string }>()
  const router  = useRouter()
  const [messages, setMessages] = useState<CM[]>([])
  const [input, setInput]       = useState('')
  const [sending, setSending]   = useState(false)
  const [sessionId, setSessionId] = useState<string | undefined>()
  const bottomRef = useRef<HTMLDivElement>(null)

  const navItems = [
    { href: `/workspace/${id}`,         icon: FileText,      label: 'Documents' },
    { href: `/workspace/${id}/survey`,  icon: BookOpen,      label: 'Survey' },
    { href: `/workspace/${id}/chat`,    icon: MessageSquare, label: 'Chat',  active: true },
    { href: `/workspace/${id}/admin`,   icon: BarChart3,     label: 'Admin' },
  ]

  useEffect(() => {
    if (!isAuthenticated()) router.push('/')
  }, [router])

  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => { scrollToBottom() }, [messages, scrollToBottom])

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || sending) return
    const question = input.trim()
    setInput('')
    setSending(true)

    const userMsg: CM = {
      id: Date.now().toString(), role: 'user', content: question,
      citations: null, retrieval_trace: null, grounded: true,
      confidence_score: 1, insufficient_evidence: false,
      created_at: new Date().toISOString()
    }
    setMessages(p => [...p, userMsg])

    try {
      const res = await chatQuery(id, question, sessionId)
      const asst: CM = res.data
      if (!sessionId) {
        // extract session from response — we need to fetch messages to get session_id
        // For now store it from next successful call
      }
      setMessages(p => [...p, asst])
      setSessionId(asst.id ? sessionId : sessionId)
    } catch {
      const err: CM = {
        id: Date.now().toString(), role: 'assistant',
        content: 'Sorry, something went wrong. Please try again.',
        citations: null, retrieval_trace: null, grounded: false,
        confidence_score: 0, insufficient_evidence: true,
        created_at: new Date().toISOString()
      }
      setMessages(p => [...p, err])
    } finally {
      setSending(false)
    }
  }

  const suggestions = [
    'What are the main findings?',
    'What methods were used?',
    'What are the research gaps?',
    'Which claims are weakly supported?',
  ]

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar title="Chat" />
      <div className="max-w-5xl mx-auto px-6 py-6 w-full flex flex-col flex-1">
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

        {/* Messages */}
        <div className="flex-1 bg-white rounded-xl border border-gray-100 shadow-sm flex flex-col">
          <div className="flex-1 overflow-y-auto p-6 space-y-6 min-h-[400px] max-h-[60vh]">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full gap-4 text-center">
                <MessageSquare className="w-12 h-12 text-gray-200" />
                <div>
                  <p className="font-medium text-gray-600">Ask anything about your documents</p>
                  <p className="text-sm text-gray-400 mt-1">Every answer is grounded in your uploaded content</p>
                </div>
                <div className="grid grid-cols-2 gap-2 mt-2 w-full max-w-md">
                  {suggestions.map(s => (
                    <button key={s} onClick={() => setInput(s)}
                      className="text-left text-xs text-gray-600 bg-gray-50 hover:bg-primary-50 hover:text-primary-700
                        border border-gray-100 rounded-lg px-3 py-2 transition-colors">
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map(msg => <ChatMessageComponent key={msg.id} msg={msg} />)
            )}
            {sending && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                  <Loader2 className="w-4 h-4 text-gray-500 animate-spin" />
                </div>
                <div className="bg-white border border-gray-100 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
                  <div className="flex gap-1">
                    {[0,1,2].map(i => (
                      <span key={i} className="w-2 h-2 bg-gray-300 rounded-full animate-bounce"
                        style={{ animationDelay: `${i * 0.15}s` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <div className="border-t border-gray-100 p-4">
            <form onSubmit={sendMessage} className="flex gap-3">
              <input value={input} onChange={e => setInput(e.target.value)}
                placeholder="Ask a question about your documents..."
                className="input flex-1" disabled={sending} />
              <button type="submit" disabled={!input.trim() || sending}
                className="btn-primary flex items-center gap-2 px-4">
                {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  )
}