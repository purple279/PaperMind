import { ArrowLeftRight, LoaderCircle } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import type { Paper } from '../App'
import { comparePapers, type AskResponse } from '../services/api'
import { CitationCard } from '../components/CitationCard'
import { MarkdownAnswer } from '../components/MarkdownAnswer'

interface ComparePapersProps {
  papers: Paper[]
}

export function ComparePapers({ papers }: ComparePapersProps) {
  const [firstPaper, setFirstPaper] = useState('')
  const [secondPaper, setSecondPaper] = useState('')
  const [question, setQuestion] = useState('')
  const [response, setResponse] = useState<AskResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  const compare = async (event: FormEvent) => {
    event.preventDefault()
    if (!firstPaper || !secondPaper || firstPaper === secondPaper || !question.trim()) return

    setIsLoading(true)
    setError('')

    try {
      const comparison = await comparePapers(firstPaper, secondPaper, question)
      setResponse(comparison)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Comparison failed.')
    } finally {
      setIsLoading(false)
    }
  }

  const isReady = papers.length >= 2

  return (
    <div className="page">
      {!isReady ? (
        <section className="empty-panel">
          <ArrowLeftRight size={34} />
          <h2>Upload two papers to compare</h2>
          <p>Comparison asks the same question against two selected documents.</p>
        </section>
      ) : (
        <>
          <form className="compare-controls" onSubmit={compare}>
            <label>
              First paper
              <select value={firstPaper} onChange={(event) => setFirstPaper(event.target.value)}>
                <option value="">Select paper</option>
                {papers.map((paper) => (
                  <option value={paper.documentName} key={paper.documentId}>{paper.displayName}</option>
                ))}
              </select>
            </label>
            <ArrowLeftRight size={20} />
            <label>
              Second paper
              <select value={secondPaper} onChange={(event) => setSecondPaper(event.target.value)}>
                <option value="">Select paper</option>
                {papers.map((paper) => (
                  <option value={paper.documentName} key={paper.documentId}>{paper.displayName}</option>
                ))}
              </select>
            </label>
            <label className="compare-question">
              Comparison question
              <input
                value={question}
                placeholder="How do these papers approach..."
                onChange={(event) => setQuestion(event.target.value)}
              />
            </label>
            <button
              className="primary-button"
              type="submit"
              disabled={!firstPaper || !secondPaper || firstPaper === secondPaper || !question.trim() || isLoading}
            >
              {isLoading ? <LoaderCircle className="spin" size={18} /> : <ArrowLeftRight size={18} />}
              Compare
            </button>
          </form>

          {error ? <p className="message error-message">{error}</p> : null}

          {response ? (
            <article className="comparison-card">
              <p className="eyebrow">Integrated comparison</p>
              <div className="comparison-answer">
                <MarkdownAnswer content={response.answer} />
              </div>
              <span className="verification-badge">{response.verification.status}</span>
              {response.citations.length > 0 ? (
                <div className="citations">
                  <h3>Citations and supporting evidence</h3>
                  {response.citations.map((citation, index) => (
                    <CitationCard citation={citation} index={index} key={`${citation.chunk_id}-${index}`} />
                  ))}
                </div>
              ) : null}
            </article>
          ) : null}
        </>
      )}
    </div>
  )
}
