'use client'
import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { ChatMessage as CM, Citation } from '@/types'
import { ChevronDown, ChevronUp, User, Bot, AlertTriangle, CheckCircle, XCircle } from 'lucide-react'
import ConfidenceBadge from './ConfidenceBadge'

function CitationCard({ c }: { c: Citation }) {
  return (
    <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 text-xs">
      <div className="flex items-center justify-between mb-1">
        <span className="font-medium text-blue-800 truncate">{c.document_title}</span>
        <span className="text-blue-500 ml-2 flex-shrink-0">p.{c.page}</span>
      </div>
      <p className="text-blue-700 italic">"{c.quote}"</p>
      <p className="text-blue-400 mt-1">Relevance: {Math.round(c.relevance_score * 100)}%</p>
    </div>
  )
}

export default function ChatMessageComponent({ msg }: { msg: CM }) {
  const [showCitations, setShowCitations]   = useState(false)
  const [showTrace, setShowTrace]           = useState(false)
  const isUser = msg.role === 'user'

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0
        ${isUser ? 'bg-primary-100' : 'bg-gray-100'}`}>
        {isUser ? <User className="w-4 h-4 text-primary-600" />
                : <Bot  className="w-4 h-4 text-gray-600" />}
      </div>
      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed
          ${isUser ? 'bg-primary-600 text-white rounded-tr-sm'
                   : 'bg-white border border-gray-100 text-gray-800 rounded-tl-sm shadow-sm'}`}>
          {isUser ? <p>{msg.content}</p>
                  : <ReactMarkdown className="prose prose-sm max-w-none">{msg.content}</ReactMarkdown>}
        </div>

        {!isUser && (
          <div className="flex flex-wrap items-center gap-2 px-1">
            <ConfidenceBadge score={msg.confidence_score} />
            {msg.grounded
              ? <span className="flex items-center gap-1 text-xs text-green-600"><CheckCircle className="w-3 h-3" />Grounded</span>
              : <span className="flex items-center gap-1 text-xs text-red-500"><XCircle className="w-3 h-3" />Not grounded</span>}
            {msg.insufficient_evidence && (
              <span className="flex items-center gap-1 text-xs text-yellow-600">
                <AlertTriangle className="w-3 h-3" />Insufficient evidence
              </span>
            )}
          </div>
        )}

        {!isUser && msg.citations && msg.citations.length > 0 && (
          <div className="w-full px-1">
            <button onClick={() => setShowCitations(p => !p)}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700">
              {showCitations ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              {msg.citations.length} citation{msg.citations.length > 1 ? 's' : ''}
            </button>
            {showCitations && (
              <div className="mt-2 space-y-2">
                {msg.citations.slice(0, 3).map((c, i) => <CitationCard key={i} c={c} />)}
              </div>
            )}
          </div>
        )}

        {!isUser && msg.retrieval_trace && (
          <div className="w-full px-1">
            <button onClick={() => setShowTrace(p => !p)}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700">
              {showTrace ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              Retrieval trace · {msg.retrieval_trace.latency_ms}ms
            </button>
            {showTrace && (
              <div className="mt-2 bg-gray-50 rounded-lg p-3 text-xs space-y-1">
                <p><span className="font-medium">Original:</span> {msg.retrieval_trace.query_original}</p>
                <p><span className="font-medium">Rewritten:</span> {msg.retrieval_trace.query_rewritten}</p>
                <p><span className="font-medium">Latency:</span> {msg.retrieval_trace.latency_ms}ms</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}