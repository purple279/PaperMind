import { useState } from 'react'
import type { Paper } from '../App'
import { ChatInterface } from '../components/ChatInterface'

interface ResearchChatProps {
  papers: Paper[]
}

export function ResearchChat({ papers }: ResearchChatProps) {
  const [documentName, setDocumentName] = useState('')

  return (
    <div className="page">
      <div className="context-bar">
        <label htmlFor="paper-context">Search context</label>
        <select
          id="paper-context"
          value={documentName}
          onChange={(event) => setDocumentName(event.target.value)}
        >
          <option value="">All uploaded papers</option>
          {papers.map((paper) => (
            <option value={paper.documentName} key={paper.documentId}>
              {paper.displayName}
            </option>
          ))}
        </select>
      </div>
      <ChatInterface
        documentName={documentName || undefined}
        onDocumentNameChange={(selectedDocument) => setDocumentName(selectedDocument ?? '')}
      />
    </div>
  )
}
