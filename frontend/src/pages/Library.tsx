import { FileText, MessageSquareText, Trash2 } from 'lucide-react'
import { useState } from 'react'
import type { Paper } from '../App'
import { deleteDocument } from '../services/api'

interface LibraryProps {
  papers: Paper[]
  onOpenChat: () => void
  onPaperDeleted: (documentName: string) => void
}

export function Library({ papers, onOpenChat, onPaperDeleted }: LibraryProps) {
  const [deletingName, setDeletingName] = useState('')
  const [error, setError] = useState('')

  const removePaper = async (paper: Paper) => {
    if (!window.confirm(`Delete "${paper.displayName}"?\n\nThis removes the PDF, stored chunks, and library record.`)) {
      return
    }
    setDeletingName(paper.documentName)
    setError('')
    try {
      await deleteDocument(paper.documentName)
      onPaperDeleted(paper.documentName)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'The paper could not be deleted.')
    } finally {
      setDeletingName('')
    }
  }

  return (
    <div className="page">
      {papers.length === 0 ? (
        <section className="empty-panel">
          <FileText size={34} />
          <h2>Your library is empty</h2>
          <p>Upload a paper from the dashboard to start building your research workspace.</p>
        </section>
      ) : (
        <>
          {error ? <p className="message error-message">{error}</p> : null}
          <div className="paper-grid">
            {papers.map((paper) => (
              <article className="paper-card" key={paper.documentId}>
                <div className="paper-icon"><FileText size={22} /></div>
                <div>
                  <h2>{paper.displayName}</h2>
                  <p>Ready to explore</p>
                </div>
                <div className="paper-actions">
                  <button className="secondary-button" type="button" onClick={onOpenChat}>
                    <MessageSquareText size={16} /> Chat with paper
                  </button>
                  <button
                    className="secondary-button delete-button"
                    type="button"
                    disabled={deletingName === paper.documentName}
                    onClick={() => void removePaper(paper)}
                  >
                    <Trash2 size={16} />
                    {deletingName === paper.documentName ? 'Deleting...' : 'Delete'}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
