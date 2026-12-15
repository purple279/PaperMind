import { CheckCircle2, FileUp, LoaderCircle, Upload } from 'lucide-react'
import { useRef, useState, type DragEvent } from 'react'
import type { Paper } from '../App'
import { getDisplayName, uploadDocument, type UploadResponse } from '../services/api'

interface DocumentUploadProps {
  onUpload: (paper: Paper) => void
}

export function DocumentUpload({ onUpload }: DocumentUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [status, setStatus] = useState<'idle' | 'uploading' | 'processing'>('idle')
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const [uploadedDocument, setUploadedDocument] = useState<UploadResponse | null>(null)

  const upload = async (file?: File) => {
    if (!file) return
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please choose a PDF document.')
      return
    }

    setStatus('uploading')
    setProgress(0)
    setError('')
    setUploadedDocument(null)

    try {
      const result = await uploadDocument(file, (value) => {
        setProgress(value)
        if (value === 100) setStatus('processing')
      })
      onUpload({
        documentId: result.document_id,
        documentName: result.document_name,
        displayName: getDisplayName(result.document_name),
        chunks: result.total_chunks_created,
      })
      setUploadedDocument(result)
    } catch (uploadError) {
      setError(uploadError instanceof Error
        ? uploadError.message
        : 'We couldn’t add your paper. Please try again.')
    } finally {
      setStatus('idle')
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setIsDragging(false)
    void upload(event.dataTransfer.files[0])
  }

  return (
    <section className="panel upload-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Add knowledge</p>
          <h2>Upload a research paper</h2>
        </div>
        <FileUp size={22} />
      </div>

      <div
        className={isDragging ? 'drop-zone dragging' : 'drop-zone'}
        onDragEnter={(event) => {
          event.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDragOver={(event) => event.preventDefault()}
        onDrop={handleDrop}
      >
        <Upload size={28} />
        <p>
          {status === 'uploading'
            ? 'Uploading your research paper...'
            : status === 'processing'
              ? 'Adding your research paper...'
              : 'Drag and drop your PDF here'}
        </p>
        <span>or</span>
        <button
          className="secondary-button"
          type="button"
          disabled={status !== 'idle'}
          onClick={() => inputRef.current?.click()}
        >
          {status !== 'idle' ? <LoaderCircle className="spin" size={17} /> : null}
          {status === 'uploading' ? `${progress}%` : status === 'processing' ? 'Adding...' : 'Choose a file'}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          hidden
          onChange={(event) => void upload(event.target.files?.[0])}
        />
      </div>

      {status === 'uploading' ? (
        <div className="upload-progress" aria-live="polite">
          <div className="upload-progress-label">
            <span>Uploading PDF</span>
            <span>{progress}%</span>
          </div>
          <div
            className="upload-progress-track"
            role="progressbar"
            aria-label="PDF upload progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress}
          >
            <div style={{ width: `${progress}%` }} />
          </div>
        </div>
      ) : null}

      {status === 'processing' ? (
        <div className="processing-state" aria-live="polite">
          <span className="processing-dots" aria-hidden="true"><i /><i /><i /></span>
          <span>Adding your research paper...</span>
        </div>
      ) : null}

      {error ? <p className="message error-message">{error}</p> : null}
      {uploadedDocument ? (
        <div className="upload-result" role="status">
          <CheckCircle2 size={20} />
          <div>
            <strong>{getDisplayName(uploadedDocument.document_name)}</strong>
            <p>Your paper is ready to explore.</p>
          </div>
        </div>
      ) : null}
    </section>
  )
}
