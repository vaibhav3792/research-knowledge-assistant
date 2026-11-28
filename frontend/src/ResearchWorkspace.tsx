import { useState, type FormEvent } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  FileText,
  LoaderCircle,
  MessageSquareText,
  Search,
  Sparkles,
} from 'lucide-react'

import './App.css'

type Source = {
  chunk_id: string
  document_id: string
  filename: string
  page_number: number | null
}

type QueryResponse = {
  answer: string
  sources: Source[]
}

const suggestedQuestions = [
  'What are the key findings across my research?',
  'Explain the main concepts covered in my documents.',
  'What limitations or research gaps are discussed?',
]

function getErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    if (typeof detail === 'string') return detail

    if (error.response?.status === 422) {
      return 'Please enter a valid question between 1 and 2,000 characters.'
    }

    if (!error.response) {
      return 'Could not connect to the API. Check that the backend is running.'
    }
  }

  return 'Something went wrong while researching. Please try again.'
}

export default function ResearchWorkspace() {
  const [question, setQuestion] = useState('')
  const [topK, setTopK] = useState('5')
  const [result, setResult] = useState<QueryResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [lastQuestion, setLastQuestion] = useState('')

  const askQuestion = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    const trimmedQuestion = question.trim()

    if (!trimmedQuestion || isLoading) return

    if (trimmedQuestion.length > 2000) {
      setErrorMessage('Your question must be 2,000 characters or fewer.')
      return
    }

    setErrorMessage('')
    setResult(null)
    setLastQuestion(trimmedQuestion)
    setIsLoading(true)

    try {
      const response = await axios.post<QueryResponse>('/api/v1/query', {
        question: trimmedQuestion,
        top_k: Number(topK),
      })

      setResult(response.data)
    } catch (error) {
      setErrorMessage(getErrorMessage(error))
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="page-content research-page">
      <section className="research-heading">
        <div>
          <span className="eyebrow">
            <span className="eyebrow-line" />
            YOUR RESEARCH, IN FOCUS
          </span>
          <h1>Ask better questions.</h1>
          <p>
            Explore your documents, connect ideas, and find answers grounded in your
            research.
          </p>
        </div>
        <div className="research-heading-icon">
          <MessageSquareText size={29} strokeWidth={1.3} />
        </div>
      </section>

      <section className="research-composer">
        <div className="research-composer-heading">
          <div>
            <span className="eyebrow">RESEARCH ASSISTANT</span>
            <h2>What would you like to understand?</h2>
          </div>
          <span className="research-grounded-label">
            <span />
            Grounded in your sources
          </span>
        </div>

        <form onSubmit={askQuestion}>
          <label className="research-input-label" htmlFor="research-question">
            YOUR QUESTION
          </label>
          <textarea
            id="research-question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask something about the documents in your knowledge base..."
            rows={4}
            maxLength={2000}
            disabled={isLoading}
          />

          <div className="research-composer-footer">
            <div className="research-controls">
              <label htmlFor="research-top-k">RETRIEVAL LIMIT</label>
              <select
                id="research-top-k"
                value={topK}
                onChange={(event) => setTopK(event.target.value)}
                disabled={isLoading}
              >
                <option value="3">3 sources</option>
                <option value="5">5 sources</option>
                <option value="8">8 sources</option>
                <option value="10">10 sources</option>
                <option value="15">15 sources</option>
                <option value="20">20 sources</option>
              </select>
            </div>

            <div className="research-submit-group">
              <span>{question.length}/2000</span>
              <button
                className="button-primary"
                type="submit"
                disabled={isLoading || !question.trim()}
              >
                {isLoading ? (
                  <>
                    <LoaderCircle size={16} className="research-spinner" />
                    Researching
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    Ask question
                    <ArrowRight size={15} />
                  </>
                )}
              </button>
            </div>
          </div>
        </form>
      </section>

      {errorMessage && (
        <div className="research-feedback" role="alert">
          <AlertCircle size={18} />
          <span>{errorMessage}</span>
        </div>
      )}

      {isLoading && (
        <section className="research-loading" aria-live="polite">
          <div className="research-loading-icon">
            <LoaderCircle size={23} className="research-spinner" />
          </div>
          <div>
            <strong>Working through your research.</strong>
            <p>Retrieving relevant passages and preparing a grounded answer.</p>
          </div>
        </section>
      )}

      {result && !isLoading && (
        <section className="research-results">
          <div className="research-result-heading">
            <div>
              <span className="eyebrow">YOUR RESEARCH RESULT</span>
              <h2>Here's what I found.</h2>
            </div>
            <span className="research-result-count">
              {result.sources.length} {result.sources.length === 1 ? 'source' : 'sources'}{' '}
              referenced
            </span>
          </div>

          <div className="research-question-context">
            <span>YOUR QUESTION</span>
            <p>{lastQuestion}</p>
          </div>

          <article className="research-answer">
            <div className="research-answer-title">
              <div className="research-answer-icon">
                <Sparkles size={18} />
              </div>
              <div>
                <span>GENERATED RESPONSE</span>
                <strong>Research synthesis</strong>
              </div>
            </div>
            <div className="research-answer-body">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  a: ({ children, ...props }) => (
                    <a {...props} target="_blank" rel="noreferrer">
                      {children}
                    </a>
                  ),
                }}
              >
                {result.answer.replace(
                  /\u3010(?:SOURCE:\s*)?([a-f0-9]{32,})\u3011|\[SOURCE:\s*([a-f0-9]{32,})\]/gi,
                  (_, first, second) => {
                    const sourceId = first || second
                    const sourceIndex = result.sources.findIndex(
                      (source) => source.chunk_id.toLowerCase() === sourceId.toLowerCase(),
                    )

                    return sourceIndex >= 0 ? `[${sourceIndex + 1}]` : '[source]'
                  },
                )}
              </ReactMarkdown>
            </div>
          </article>

          <section className="research-sources">
            <div className="research-sources-heading">
              <div>
                <span className="eyebrow">TRACEABLE KNOWLEDGE</span>
                <h3>Sources referenced.</h3>
              </div>
              <span>{result.sources.length} retrieved</span>
            </div>

            {result.sources.length === 0 ? (
              <div className="research-no-sources">
                <BookOpen size={19} />
                <p>
                  No source passages were retrieved for this question. The answer may
                  indicate that your documents do not contain relevant information.
                </p>
              </div>
            ) : (
              <div className="research-source-list">
                {result.sources.map((source, index) => (
                  <article
                    className="research-source-card"
                    key={`${source.chunk_id}-${index}`}
                  >
                    <div className="research-source-number">
                      {String(index + 1).padStart(2, '0')}
                    </div>
                    <div className="research-source-icon">
                      <FileText size={19} />
                    </div>
                    <div className="research-source-copy">
                      <strong>{source.filename}</strong>
                      <span>
                        {source.page_number !== null
                          ? `Page ${source.page_number}`
                          : 'Page not available'}
                      </span>
                    </div>
                    <CheckCircle2 size={16} className="research-source-check" />
                  </article>
                ))}
              </div>
            )}
          </section>
        </section>
      )}

      {!result && !isLoading && (
        <section className="research-suggestions">
          <div className="research-suggestions-heading">
            <div>
              <span className="eyebrow">A FEW PLACES TO START</span>
              <h2>Follow your curiosity.</h2>
            </div>
            <Search size={19} />
          </div>

          <div className="research-suggestion-list">
            {suggestedQuestions.map((suggestion, index) => (
              <button
                className="research-suggestion"
                key={suggestion}
                type="button"
                onClick={() => {
                  setQuestion(suggestion)
                  setErrorMessage('')
                }}
              >
                <span className="research-suggestion-number">0{index + 1}</span>
                <span>{suggestion}</span>
                <ArrowRight size={16} />
              </button>
            ))}
          </div>
          <p className="research-suggestion-note">
            Suggested questions are starting points. Ask anything relevant to your
            uploaded research.
          </p>
        </section>
      )}

      <footer className="page-footer">
        <span>FOLIO — A SPACE FOR THOUGHTFUL RESEARCH</span>
        <span>
          BUILT FOR CURIOSITY <span className="footer-star">✳</span>
        </span>
      </footer>
    </div>
  )
}
