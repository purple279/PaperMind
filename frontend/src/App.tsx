import { useEffect, useState } from 'react'
import './App.css'
import { Header } from './components/Header'
import { Sidebar, type Page } from './components/Sidebar'
import { ComparePapers } from './pages/ComparePapers'
import { Dashboard } from './pages/Dashboard'
import { Library } from './pages/Library'
import { ResearchChat } from './pages/ResearchChat'
import { listDocuments } from './services/api'

export interface Paper {
  documentId: string
  documentName: string
  displayName: string
  chunks: number
}

function App() {
  const [activePage, setActivePage] = useState<Page>(() => {
    const saved = localStorage.getItem('activePage')
    return saved === 'dashboard' || saved === 'library' || saved === 'chat' || saved === 'compare'
      ? saved
      : 'dashboard'
  })
  const [papers, setPapers] = useState<Paper[]>([])

  useEffect(() => {
    localStorage.setItem('activePage', activePage)
  }, [activePage])

  useEffect(() => {
    let cancelled = false
    void listDocuments().then((documents) => {
      if (cancelled) return
      setPapers(documents.map((document) => ({
        documentId: document.document_id,
        documentName: document.document_name,
        displayName: document.display_name,
        chunks: document.chunks,
      })))
    }).catch(() => {
      // The upload workflow remains available even if the library reload fails.
    })
    return () => { cancelled = true }
  }, [])

  const addPaper = (paper: Paper) => {
    setPapers((current) => [paper, ...current])
  }

  const removePaper = (documentName: string) => {
    setPapers((current) =>
      current.filter((paper) => paper.documentName !== documentName)
    )
  }

  const renderPage = () => {
    switch (activePage) {
      case 'library':
        return (
          <Library
            papers={papers}
            onOpenChat={() => setActivePage('chat')}
            onPaperDeleted={removePaper}
          />
        )
      case 'chat':
        return <ResearchChat papers={papers} />
      case 'compare':
        return <ComparePapers papers={papers} />
      default:
        return <Dashboard papers={papers} onUpload={addPaper} />
    }
  }

  return (
    <div className="app-shell">
      <Sidebar activePage={activePage} onNavigate={setActivePage} />
      <div className="app-content">
        <Header activePage={activePage} />
        <main>{renderPage()}</main>
      </div>
    </div>
  )
}

export default App
