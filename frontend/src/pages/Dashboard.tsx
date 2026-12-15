import { Database, FileText, Sparkles } from 'lucide-react'
import type { Paper } from '../App'
import { DocumentUpload } from '../components/DocumentUpload'

interface DashboardProps {
  papers: Paper[]
  onUpload: (paper: Paper) => void
}

export function Dashboard({ papers, onUpload }: DashboardProps) {
  const chunks = papers.reduce((total, paper) => total + paper.chunks, 0)

  return (
    <div className="page dashboard-page">
      <section className="hero-card">
        <div>
          <p className="eyebrow">AI-powered literature review</p>
          <h2>Turn papers into answers you can verify.</h2>
          <p>
            Upload research papers, ask focused questions, and trace every answer
            back to the source passages.
          </p>
        </div>
        <Sparkles size={48} />
      </section>

      <div className="stats-grid">
        <article className="stat-card">
          <FileText size={20} />
          <div><strong>{papers.length}</strong><span>Uploaded papers</span></div>
        </article>
        <article className="stat-card">
          <Database size={20} />
          <div><strong>{chunks > 0 ? 'Ready' : '—'}</strong><span>Research workspace</span></div>
        </article>
      </div>

      <DocumentUpload onUpload={onUpload} />
    </div>
  )
}
