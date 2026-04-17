import { Document } from '@/types'
import { FileText, Trash2, CheckCircle, Clock, XCircle, Loader2 } from 'lucide-react'
import { deleteDocument } from '@/lib/api'

const StatusIcon = ({ status }: { status: Document['status'] }) => {
  if (status === 'indexed')    return <CheckCircle className="w-4 h-4 text-green-500" />
  if (status === 'processing') return <Loader2 className="w-4 h-4 text-yellow-500 animate-spin" />
  if (status === 'failed')     return <XCircle className="w-4 h-4 text-red-500" />
  return <Clock className="w-4 h-4 text-gray-400" />
}

const statusLabel: Record<Document['status'], string> = {
  uploaded: 'Uploaded', processing: 'Processing', indexed: 'Indexed', failed: 'Failed'
}

interface Props { doc: Document; onDeleted: () => void }

export default function DocumentCard({ doc, onDeleted }: Props) {
  const handleDelete = async () => {
    if (!confirm(`Delete "${doc.filename}"?`)) return
    await deleteDocument(doc.id)
    onDeleted()
  }

  return (
    <div className="card hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className="w-10 h-10 bg-primary-50 rounded-lg flex items-center justify-center flex-shrink-0">
            <FileText className="w-5 h-5 text-primary-600" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="font-medium text-gray-900 truncate">{doc.filename}</p>
            {doc.title && <p className="text-sm text-gray-600 truncate">{doc.title}</p>}
            <div className="flex items-center gap-3 mt-2 flex-wrap">
              <div className="flex items-center gap-1">
                <StatusIcon status={doc.status} />
                <span className="text-xs text-gray-500">{statusLabel[doc.status]}</span>
              </div>
              {doc.authors && doc.authors.length > 0 && (
                <span className="text-xs text-gray-400">{doc.authors.join(', ')}</span>
              )}
              {doc.year && <span className="text-xs text-gray-400">{doc.year}</span>}
              <span className="text-xs text-gray-400">{doc.chunk_count} chunks</span>
              <span className="text-xs text-gray-400 uppercase">{doc.file_type}</span>
            </div>
            {doc.error_message && (
              <p className="text-xs text-red-500 mt-1">{doc.error_message}</p>
            )}
          </div>
        </div>
        <button onClick={handleDelete} className="p-1.5 text-gray-400 hover:text-red-500 transition-colors ml-2">
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}