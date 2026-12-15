import { ExternalLink, Quote } from 'lucide-react'
import { getDisplayName, getDocumentUrl, type Citation } from '../services/api'

interface CitationCardProps {
  citation: Citation
  index: number
}

export function CitationCard({ citation, index }: CitationCardProps) {
  const text = citation.text ?? citation.excerpt
  const documentName = citation.document_name
  const source = documentName ? getDisplayName(documentName) : 'Research paper'
  const location = [
    citation.section ? `Section: ${citation.section}` : '',
    citation.page_start || citation.page_end
      ? `Pages ${citation.page_start ?? '?'}–${citation.page_end ?? '?'}`
      : '',
  ]
    .filter(Boolean)
    .join(' · ')

  return (
    <a
      className="citation-card"
      href={documentName ? getDocumentUrl(documentName) : undefined}
      target="_blank"
      rel="noreferrer"
      aria-label={`Open source paper: ${source}`}
    >
      <div className="citation-number"><Quote size={15} /> {index + 1}</div>
      <div>
        <strong>{source}</strong>
        {location ? <p className="citation-location">{location}</p> : null}
        {text ? <p>{String(text)}</p> : null}
      </div>
      <ExternalLink className="citation-link-icon" size={16} />
    </a>
  )
}
