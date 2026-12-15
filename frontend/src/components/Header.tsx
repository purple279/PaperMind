import { ThemeToggle } from './ThemeToggle'
import type { Page } from './Sidebar'

interface HeaderProps {
  activePage: Page
}

const titles: Record<Page, string> = {
  dashboard: 'Dashboard',
  library: 'Research library',
  chat: 'Research chat',
  compare: 'Compare papers',
}

export function Header({ activePage }: HeaderProps) {
  return (
    <header className="topbar">
      <div>
        <p className="eyebrow">Research workspace</p>
        <h1>{titles[activePage]}</h1>
      </div>
      <ThemeToggle />
    </header>
  )
}
