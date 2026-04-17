'use client'
import { useEffect, useState, useCallback, useRef } from 'react'
import { useParams, useRouter } from 'next/navigation'
import ReactMarkdown from 'react-markdown'
import { getSurveys, generateSurvey, getSurvey, cancelSurvey } from '@/lib/api'
import { isAuthenticated } from '@/lib/auth'
import { Survey, SurveySectionData } from '@/types'
import Navbar from '@/components/Navbar'
import ConfidenceBadge from '@/components/ConfidenceBadge'
import {
  FileText, MessageSquare, BarChart3, BookOpen,
  Loader2, RefreshCw, Play, ChevronDown, ChevronUp,
  AlertTriangle, Square
} from 'lucide-react'
import Link from 'next/link'


function SectionBlock({ sec, idx }: { sec: SurveySectionData; idx: number }) {
  const [open, setOpen] = useState(idx === 0)
  return (
    <div className="border border-gray-100 rounded-xl overflow-hidden">
      <button onClick={() => setOpen(p => !p)}
        className="w-full flex items-center justify-between px-5 py-4 bg-white hover:bg-gray-50 transition-colors">
        <div className="flex items-center gap-3">
          <span className="w-6 h-6 rounded-full bg-primary-100 text-primary-700 text-xs flex items-center justify-center font-bold">{idx + 1}</span>
          <span className="font-medium text-gray-900 text-left">{sec.heading}</span>
        </div>
        <div className="flex items-center gap-3">
          <ConfidenceBadge score={sec.confidence} />
          {open ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
        </div>
      </button>
      {open && (
        <div className="px-5 py-4 border-t border-gray-50 bg-gray-50">
          <div className="prose prose-sm max-w-none text-gray-700">
            <ReactMarkdown>{sec.content}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  )
}


export default function SurveyPage() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()

  const [surveys, setSurveys]     = useState<Survey[]>([])
  const [current, setCurrent]     = useState<Survey | null>(null)
  const [loading, setLoading]     = useState(true)
  const [generating, setGen]      = useState(false)
  const [cancelling, setCancelling] = useState(false)
  const [polling, setPolling]     = useState(false)
  const pollRef                   = useRef<ReturnType<typeof setInterval> | null>(null)

  const navItems = [
    { href: `/workspace/${id}`,        icon: FileText,      label: 'Documents' },
    { href: `/workspace/${id}/survey`, icon: BookOpen,      label: 'Survey',   active: true },
    { href: `/workspace/${id}/chat`,   icon: MessageSquare, label: 'Chat' },
    { href: `/workspace/${id}/admin`,  icon: BarChart3,     label: 'Admin' },
  ]

  // ── Stop any running poll ──────────────────────────────────────────
  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
    setPolling(false)
  }

  // ── Load surveys — but DO NOT auto-generate ────────────────────────
  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getSurveys(id)
      setSurveys(res.data)
      if (res.data.length > 0) {
        const latest = res.data[res.data.length - 1]
        setCurrent(latest)
      }
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    if (!isAuthenticated()) { router.push('/'); return }
    load()
  }, [router, load])

  // ── Start polling when status is generating/pending ───────────────
  const startPolling = useCallback((surveyId: string) => {
    stopPolling()
    setPolling(true)
    pollRef.current = setInterval(async () => {
      try {
        const res = await getSurvey(surveyId)
        setCurrent(res.data)
        if (
          res.data.status === 'done' ||
          res.data.status === 'failed' ||
          res.data.status === 'cancelled'
        ) {
          stopPolling()
          setGen(false)
          setCancelling(false)
        }
      } catch {
        stopPolling()
      }
    }, 2000) // poll every 2 seconds
  }, [])

  // ── Auto-start polling if page loaded mid-generation ─────────────
  useEffect(() => {
    if (
      current &&
      (current.status === 'generating' || current.status === 'pending') &&
      !pollRef.current
    ) {
      setGen(true)
      startPolling(current.id)
    }
    return () => { /* cleanup on unmount */ stopPolling() }
  }, [current?.id, current?.status])

  // ── Generate survey ───────────────────────────────────────────────
  const handleGenerate = async () => {
    setGen(true)
    setCancelling(false)
    try {
      const res = await generateSurvey(id, 'Literature Survey')
      setCurrent(res.data)
      startPolling(res.data.id)
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to start survey generation.')
      setGen(false)
    }
  }

  // ── Cancel survey ─────────────────────────────────────────────────
  const handleCancel = async () => {
    if (!current) return
    setCancelling(true)
    try {
      await cancelSurvey(current.id)
      // polling will detect status=cancelled and stop itself
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to cancel.')
      setCancelling(false)
    }
  }

  // ── Export markdown ───────────────────────────────────────────────
  const exportMarkdown = () => {
    if (!current?.survey_json) return
    const { survey_title, overview, sections, contradictions } = current.survey_json

    let md = `# ${survey_title}\n\n`
    if (overview) md += `## Overview\n\n${overview}\n\n`
    sections.forEach((s, i) => {
      md += `## ${i + 1}. ${s.heading}\n\n${s.content}\n\n`
      md += `*Confidence: ${Math.round(s.confidence * 100)}%*\n\n---\n\n`
    })
    if (contradictions?.length > 0) {
      md += `## ⚠️ Contradictions Detected\n\n`
      contradictions.forEach(c => {
        md += `**${c.topic}**\n- Claim A (${c.claim_a.document}): ${c.claim_a.text}\n- Claim B (${c.claim_b.document}): ${c.claim_b.text}\n\n`
      })
    }

    const blob = new Blob([md], { type: 'text/markdown' })
    const a    = document.createElement('a')
    a.href     = URL.createObjectURL(blob)
    a.download = `${survey_title.replace(/\s+/g, '_')}.md`
    a.click()
  }

  const isGenerating = current?.status === 'generating' || current?.status === 'pending'

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar title="Survey" />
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

        {/* Header + Actions */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">Literature Survey</h1>
            <p className="text-sm text-gray-500">AI-generated from your uploaded documents</p>
          </div>
          <div className="flex gap-2">
            <button onClick={load} className="btn-secondary flex items-center gap-2">
              <RefreshCw className="w-4 h-4" />
            </button>

            {/* Cancel button — shown while generating */}
            {isGenerating && (
              <button
                onClick={handleCancel}
                disabled={cancelling}
                className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-red-500 text-white hover:bg-red-600 disabled:opacity-50 transition-colors"
              >
                {cancelling
                  ? <Loader2 className="w-4 h-4 animate-spin" />
                  : <Square className="w-4 h-4" />}
                {cancelling ? 'Cancelling...' : 'Stop'}
              </button>
            )}

            {/* Generate button — hidden while generating */}
            {!isGenerating && (
              <button
                onClick={handleGenerate}
                disabled={generating}
                className="btn-primary flex items-center gap-2"
              >
                {generating
                  ? <Loader2 className="w-4 h-4 animate-spin" />
                  : <Play className="w-4 h-4" />}
                Generate Survey
              </button>
            )}

            {current?.status === 'done' && (
              <button onClick={exportMarkdown} className="btn-secondary">
                Export MD
              </button>
            )}
          </div>
        </div>

        {/* Body */}
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="w-8 h-8 text-primary-500 animate-spin" />
          </div>

        ) : !current ? (
          <div className="card text-center py-16">
            <BookOpen className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500 mb-4">No survey yet. Upload documents and click Generate Survey.</p>
          </div>

        ) : isGenerating ? (
          <div className="card text-center py-16">
            <Loader2 className="w-10 h-10 text-primary-500 animate-spin mx-auto mb-4" />
            <p className="font-medium text-gray-700">Generating your literature survey...</p>
            <p className="text-sm text-gray-400 mt-1">This may take 30–90 seconds</p>
            {polling && (
              <p className="text-xs text-gray-400 mt-2">Auto-refreshing every 2 seconds</p>
            )}
            <button
              onClick={handleCancel}
              disabled={cancelling}
              className="mt-6 inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-red-100 text-red-600 hover:bg-red-200 disabled:opacity-50 transition-colors"
            >
              {cancelling ? <Loader2 className="w-4 h-4 animate-spin" /> : <Square className="w-4 h-4" />}
              {cancelling ? 'Cancelling...' : 'Stop Generation'}
            </button>
          </div>

        ) : current.status === 'cancelled' ? (
  <div className="card text-center py-16">
    <Square className="w-10 h-10 text-gray-400 mx-auto mb-3" />
    <p className="text-gray-600 font-medium">Survey generation was stopped</p>
    <p className="text-sm text-gray-400 mt-1">
      {(current.survey_json?.sections?.length ?? 0) > 0
        ? `${current.survey_json!.sections.length} sections were saved before stopping`
        : 'No sections were saved'}
    </p>
    <button onClick={handleGenerate}
      className="mt-4 btn-primary inline-flex items-center gap-2">
      <Play className="w-4 h-4" /> Generate Again
    </button>
  </div>

        ) : current.status === 'failed' ? (
          <div className="card text-center py-16">
            <AlertTriangle className="w-10 h-10 text-red-400 mx-auto mb-3" />
            <p className="text-red-600 font-medium">Survey generation failed</p>
            <p className="text-sm text-gray-400 mt-1">Check that documents are indexed, then try again</p>
            <button onClick={handleGenerate}
              className="mt-4 btn-primary inline-flex items-center gap-2">
              <Play className="w-4 h-4" /> Try Again
            </button>
          </div>

        ) : current.survey_json ? (
          <div className="space-y-4">
            {/* Overview */}
            <div className="card">
              <div className="flex items-center justify-between mb-3">
                <h2 className="font-bold text-gray-900 text-lg">{current.title}</h2>
                <ConfidenceBadge score={current.confidence_score} />
              </div>
              {current.survey_json.overview && (
                <p className="text-gray-600 text-sm leading-relaxed">{current.survey_json.overview}</p>
              )}
              <div className="flex gap-4 mt-3 text-xs text-gray-400">
                <span>{current.survey_json.sections.length} sections</span>
                <span>{current.survey_json.doc_count} documents</span>
                <span>{Math.round(current.confidence_score * 100)}% avg confidence</span>
              </div>
            </div>

            {/* Contradictions */}
            {current.survey_json.contradictions?.length > 0 && (
              <div className="card border-yellow-200 bg-yellow-50">
                <div className="flex items-center gap-2 mb-3">
                  <AlertTriangle className="w-4 h-4 text-yellow-600" />
                  <h3 className="font-semibold text-yellow-800">Contradictions Detected</h3>
                </div>
                {current.survey_json.contradictions.map((c, i) => (
                  <div key={i} className="bg-white rounded-lg p-3 mb-2 text-sm border border-yellow-100">
                    <p className="font-medium text-gray-800 mb-1">{c.topic}</p>
                    <p className="text-gray-600">A: {c.claim_a.text}</p>
                    <p className="text-gray-600">B: {c.claim_b.text}</p>
                    <span className={`text-xs mt-1 inline-block ${
                      c.severity === 'high'   ? 'text-red-500' :
                      c.severity === 'medium' ? 'text-yellow-600' : 'text-gray-400'}`}>
                      {c.severity} severity
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Sections */}
            <div className="space-y-3">
              {current.survey_json.sections.map((sec, i) => (
                <SectionBlock key={i} sec={sec} idx={i} />
              ))}
            </div>
          </div>
        ) : null}

      </div>
    </div>
  )
}