import { useState } from 'react'
import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  Command,
  FileText,
  FolderOpen,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Plus,
  Search,
  Settings2,
  Sparkles,
  Upload,
  X,
} from 'lucide-react'
import DocumentsPage from './DocumentsPage'
import ResearchWorkspace from './ResearchWorkspace'
import './App.css'

const navigation = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'Documents', icon: FolderOpen },
  { label: 'Research workspace', icon: MessageSquareText },
  { label: 'Evaluation', icon: Activity },
]

const recentActivity = [
  {
    title: 'Understanding retrieval-augmented generation',
    detail: 'Research session · 8 sources referenced',
    date: 'Today',
    type: 'Research',
  },
  {
    title: 'Attention Is All You Need',
    detail: 'Document uploaded · 12 pages indexed',
    date: 'Yesterday',
    type: 'Document',
  },
  {
    title: 'Vector databases and semantic search',
    detail: 'Research session · 5 sources referenced',
    date: 'Yesterday',
    type: 'Research',
  },
]

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const handleNavigation = (label: string) => {
    setActivePage(label)
    setSidebarOpen(false)
  }

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="sidebar-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark">
            <BookOpen size={19} strokeWidth={1.7} />
          </div>
          <div className="brand-copy">
            <span className="brand-name">folio</span>
            <span className="brand-caption">RESEARCH INTELLIGENCE</span>
          </div>
          <button
            className="icon-button sidebar-close"
            aria-label="Close sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">R</div>
          <div className="workspace-copy">
            <span>My workspace</span>
            <small>Personal library</small>
          </div>
          <ChevronDown size={15} className="muted-icon" />
        </div>

        <div className="nav-section">
          <span className="nav-heading">WORKSPACE</span>
          <nav aria-label="Main navigation">
            {navigation.map(({ label, icon: Icon }) => (
              <button
                key={label}
                className={`nav-link ${activePage === label ? 'nav-link-active' : ''}`}
                onClick={() => handleNavigation(label)}
              >
                <Icon size={17} strokeWidth={1.7} />
                <span>{label}</span>
                {label === 'Documents' && <span className="nav-count">12</span>}
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-bottom">
          <div className="storage-card">
            <div className="storage-heading">
              <span>Library storage</span>
              <span>24%</span>
            </div>
            <div className="storage-track">
              <div className="storage-fill" />
            </div>
            <small>12 of 50 documents used</small>
          </div>

          <button
            className={`nav-link ${activePage === 'Settings' ? 'nav-link-active' : ''}`}
            onClick={() => handleNavigation('Settings')}
          >
            <Settings2 size={17} strokeWidth={1.7} />
            <span>Settings</span>
          </button>

          <div className="profile">
            <div className="profile-avatar">RK</div>
            <div className="profile-copy">
              <strong>Researcher</strong>
              <span>Personal account</span>
            </div>
            <MoreDots />
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button mobile-menu"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={20} />
            </button>
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-separator">/</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <label className="search-box">
              <Search size={16} />
              <input
                type="search"
                placeholder="Search your knowledge..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                aria-label="Search your knowledge"
              />
              <kbd>
                <Command size={11} /> K
              </kbd>
            </label>
            <div className="topbar-divider" />
            <span className="status-indicator">
              <span />
              System ready
            </span>
          </div>
        </header>

        {activePage === 'Overview' ? (
          <div className="page-content">
            <section className="welcome-section">
              <div className="welcome-copy">
                <span className="eyebrow">
                  <span className="eyebrow-line" />
                  YOUR RESEARCH, IN FOCUS
                </span>
                <h1>
                  Think deeper.
                  <br />
                  <span>Discover more.</span>
                </h1>
                <p>
                  Your personal research space. Bring your knowledge together, ask better
                  questions, and find the answers that matter.
                </p>
                <div className="welcome-actions">
                  <button
                    className="button-primary"
                    onClick={() => handleNavigation('Research workspace')}
                  >
                    <Sparkles size={16} />
                    Start researching
                    <ArrowRight size={15} />
                  </button>
                  <button
                    className="button-secondary"
                    onClick={() => handleNavigation('Documents')}
                  >
                    <Upload size={16} />
                    Add documents
                  </button>
                </div>
              </div>
              <div className="welcome-art" aria-hidden="true">
                <div className="art-orbit orbit-one" />
                <div className="art-orbit orbit-two" />
                <div className="art-center">
                  <BookOpen size={35} strokeWidth={1.1} />
                </div>
                <div className="art-node node-one">
                  <FileText size={17} />
                </div>
                <div className="art-node node-two">
                  <Sparkles size={17} />
                </div>
                <div className="art-node node-three">
                  <Search size={17} />
                </div>
                <span className="art-caption">KNOWLEDGE, CONNECTED</span>
              </div>
              <div className="welcome-index">01 — 04</div>
            </section>

            <section className="stats-section">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">YOUR LIBRARY</span>
                  <h2>A little perspective.</h2>
                </div>
                <span className="section-note">Workspace overview</span>
              </div>

              <div className="stats-grid">
                <StatCard
                  label="Documents indexed"
                  value="12"
                  note="Across your library"
                  icon={<FileText size={18} />}
                  trend="Library"
                />
                <StatCard
                  label="Research sessions"
                  value="08"
                  note="Questions explored"
                  icon={<MessageSquareText size={18} />}
                  trend="Research"
                />
                <StatCard
                  label="Sources retrieved"
                  value="64"
                  note="Relevant passages found"
                  icon={<BookOpen size={18} />}
                  trend="Knowledge"
                />
                <StatCard
                  label="Evaluation score"
                  value="92%"
                  note="Retrieval quality"
                  icon={<Activity size={18} />}
                  trend="Quality"
                />
              </div>
            </section>

            <section className="lower-grid">
              <div className="activity-panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">RECENTLY IN MOTION</span>
                    <h2>Pick up where you left off.</h2>
                  </div>
                  <button
                    className="text-action"
                    onClick={() => handleNavigation('Research workspace')}
                  >
                    View all <ArrowRight size={14} />
                  </button>
                </div>

                <div className="activity-list">
                  {recentActivity.map((item, index) => (
                    <button
                      className="activity-item"
                      key={item.title}
                      onClick={() =>
                        handleNavigation(
                          item.type === 'Document' ? 'Documents' : 'Research workspace',
                        )
                      }
                    >
                      <div className={`activity-icon activity-icon-${index}`}>
                        {item.type === 'Document' ? (
                          <FileText size={18} />
                        ) : (
                          <MessageSquareText size={18} />
                        )}
                      </div>
                      <div className="activity-copy">
                        <strong>{item.title}</strong>
                        <span>{item.detail}</span>
                      </div>
                      <span className="activity-date">{item.date}</span>
                      <ArrowUpRight size={15} className="activity-arrow" />
                    </button>
                  ))}
                </div>
              </div>

              <div className="quick-panel">
                <span className="eyebrow">A GOOD PLACE TO BEGIN</span>
                <h2>What would you like to explore?</h2>
                <p>
                  Turn the documents you already have into knowledge you can actually use.
                </p>

                <button
                  className="quick-action"
                  onClick={() => handleNavigation('Documents')}
                >
                  <div className="quick-icon">
                    <FolderOpen size={18} />
                  </div>
                  <span>
                    <strong>Build your library</strong>
                    <small>Bring your research together</small>
                  </span>
                  <ArrowRight size={16} />
                </button>

                <button
                  className="quick-action"
                  onClick={() => handleNavigation('Research workspace')}
                >
                  <div className="quick-icon">
                    <Sparkles size={18} />
                  </div>
                  <span>
                    <strong>Ask a question</strong>
                    <small>Find answers across your sources</small>
                  </span>
                  <ArrowRight size={16} />
                </button>

                <div className="quick-footnote">
                  <span className="footnote-dot" />
                  Grounded in your own documents
                </div>
              </div>
            </section>

            <footer className="page-footer">
              <span>FOLIO — A SPACE FOR THOUGHTFUL RESEARCH</span>
              <span>
                BUILT FOR CURIOSITY <span className="footer-star">✳</span>
              </span>
            </footer>
          </div>
        ) : activePage === 'Documents' ? (
          <DocumentsPage />
        ) : activePage === 'Research workspace' ? (
          <ResearchWorkspace />
        ) : (
          <div className="placeholder-page">
            <span className="eyebrow">YOUR WORKSPACE</span>
            <div className="placeholder-icon">
              <BookOpen size={25} />
            </div>
            <h1>{activePage}</h1>
            <p>
              This part of your research workspace is coming next. The dashboard is ready;
              we're building each section around your existing research API.
            </p>
            <button
              className="button-secondary"
              onClick={() => handleNavigation('Overview')}
            >
              <ArrowRight size={15} />
              Return to overview
            </button>
          </div>
        )}
      </main>
    </div>
  )
}

function StatCard({
  label,
  value,
  note,
  icon,
  trend,
}: {
  label: string
  value: string
  note: string
  icon: React.ReactNode
  trend: string
}) {
  return (
    <article className="stat-card">
      <div className="stat-top">
        <span className="stat-icon">{icon}</span>
        <span className="stat-trend">{trend}</span>
      </div>
      <span className="stat-label">{label}</span>
      <div className="stat-value-row">
        <strong>{value}</strong>
        <ArrowDownRight size={16} className="stat-arrow" />
      </div>
      <span className="stat-note">{note}</span>
    </article>
  )
}

function MoreDots() {
  return (
    <button className="icon-button profile-menu" aria-label="Account menu">
      <Plus size={17} />
    </button>
  )
}

export default App
