import {
  BookOpenText,
  Columns3,
  LayoutDashboard,
  LibraryBig,
  MessageSquareText,
} from 'lucide-react'

export type Page = 'dashboard' | 'library' | 'chat' | 'compare'

interface SidebarProps {
  activePage: Page
  onNavigate: (page: Page) => void
}

const navigation = [
  { id: 'dashboard' as const, label: 'Dashboard', icon: LayoutDashboard },
  { id: 'library' as const, label: 'Library', icon: LibraryBig },
  { id: 'chat' as const, label: 'Research chat', icon: MessageSquareText },
  { id: 'compare' as const, label: 'Compare papers', icon: Columns3 },
]

export function Sidebar({ activePage, onNavigate }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark"><BookOpenText size={22} /></span>
        <span>PaperMind</span>
      </div>

      <nav aria-label="Main navigation">
        {navigation.map(({ id, label, icon: Icon }) => (
          <button
            className={activePage === id ? 'nav-item active' : 'nav-item'}
            key={id}
            type="button"
            onClick={() => onNavigate(id)}
          >
            <Icon size={19} />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span className="status-dot" />
        Local research workspace
      </div>
    </aside>
  )
}
