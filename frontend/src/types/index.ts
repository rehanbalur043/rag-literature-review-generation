export interface User {
  id: string
  email: string
  full_name: string | null
  is_active: boolean
}

export interface Workspace {
  id: string
  name: string
  description: string | null
  created_at: string
}

export interface Document {
  id: string
  filename: string
  title: string | null
  authors: string[] | null
  year: number | null
  file_type: string | null
  status: 'uploaded' | 'processing' | 'indexed' | 'failed'
  chunk_count: number
  page_count: number
  error_message: string | null
  uploaded_at: string
}

export interface Survey {
  id: string
  title: string | null
  overview: string | null
  status: 'pending' | 'generating' | 'done' | 'failed' | 'cancelled'
  confidence_score: number
  survey_json: SurveyJSON | null
  created_at: string
}

export interface SurveyJSON {
  survey_title: string
  overview: string
  sections: SurveySectionData[]
  contradictions: Contradiction[]
  doc_count: number
}

export interface SurveySectionData {
  heading: string
  content: string
  confidence: number
}

export interface Contradiction {
  topic: string
  claim_a: { text: string; chunk_id: string; document: string }
  claim_b: { text: string; chunk_id: string; document: string }
  severity: 'high' | 'medium' | 'low'
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations: Citation[] | null
  retrieval_trace: RetrievalTrace | null
  grounded: boolean
  confidence_score: number
  insufficient_evidence: boolean
  created_at: string
}

export interface Citation {
  chunk_id: string
  document_title: string
  page: string | number
  quote: string
  relevance_score: number
}

export interface RetrievalTrace {
  query_original: string
  query_rewritten: string
  latency_ms: number
}

export interface AdminMetrics {
  total_documents: number
  total_chunks: number
  total_surveys: number
  total_chat_messages: number
  total_retrieval_traces: number
  avg_groundedness_score: number
}

export interface ChatSession {
  id: string
  title: string
  created_at: string
}