import { useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  FileText,
  FolderOpen,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Search,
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
]

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)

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
              </button>
            ))}
          </nav>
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



            <div className="quick-panel" style={{ marginTop: '35px' }}>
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

            <footer className="page-footer">
              <span>FOLIO — A SPACE FOR THOUGHTFUL RESEARCH</span>
              <span>
                BUILT FOR CURIOSITY <span className="footer-star">{'\u2733'}</span>
              </span>
            </footer>
          </div>
        ) : activePage === 'Documents' ? (
          <DocumentsPage />
        ) : (
          <ResearchWorkspace />
        )}
      </main>
    </div>
  )
}

export default App
