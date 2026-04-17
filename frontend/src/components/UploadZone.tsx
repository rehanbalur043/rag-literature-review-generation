'use client'
import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, File, Loader2 } from 'lucide-react'
import { uploadDocument } from '@/lib/api'

interface Props {
  workspaceId: string
  onUploaded: () => void
}

export default function UploadZone({ workspaceId, onUploaded }: Props) {
  const [uploading, setUploading] = useState(false)
  const [status, setStatus]       = useState('')

  const onDrop = useCallback(async (files: File[]) => {
    setUploading(true)
    for (const file of files) {
      setStatus(`Uploading ${file.name}...`)
      try {
        await uploadDocument(workspaceId, file)
      } catch {
        setStatus(`Failed: ${file.name}`)
      }
    }
    setStatus('Done!')
    setUploading(false)
    onUploaded()
    setTimeout(() => setStatus(''), 2000)
  }, [workspaceId, onUploaded])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { 'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'], 'text/markdown': ['.md'] },
    disabled: uploading
  })

  return (
    <div {...getRootProps()} className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors
      ${isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-200 hover:border-primary-400 hover:bg-gray-50'}`}>
      <input {...getInputProps()} />
      {uploading ? (
        <div className="flex flex-col items-center gap-2">
          <Loader2 className="w-8 h-8 text-primary-500 animate-spin" />
          <p className="text-sm text-gray-600">{status}</p>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-2">
          <Upload className="w-8 h-8 text-gray-400" />
          <p className="font-medium text-gray-700">Drop files here or click to upload</p>
          <p className="text-xs text-gray-400">Supports PDF, DOCX, TXT, MD</p>
          {status && <p className="text-sm text-green-600 font-medium">{status}</p>}
        </div>
      )}
    </div>
  )
}